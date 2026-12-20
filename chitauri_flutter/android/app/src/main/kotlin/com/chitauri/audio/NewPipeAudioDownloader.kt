package com.chitauri.audio

import android.util.Log
import android.webkit.CookieManager
import org.schabi.newpipe.extractor.NewPipe
import org.schabi.newpipe.extractor.ServiceList
import org.schabi.newpipe.extractor.downloader.Downloader
import org.schabi.newpipe.extractor.downloader.Request
import org.schabi.newpipe.extractor.downloader.Response
import org.schabi.newpipe.extractor.exceptions.ReCaptchaException
import org.schabi.newpipe.extractor.localization.Localization
import org.schabi.newpipe.extractor.stream.AudioStream
import org.schabi.newpipe.extractor.stream.StreamInfo
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

object NewPipeAudioDownloader {
    private const val TAG = "ChitauriAudio"
    private const val USER_AGENT =
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:128.0) Gecko/20100101 Firefox/128.0"

    @Volatile
    private var initialized = false

    private val httpDownloader = object : Downloader() {
        @Throws(IOException::class, ReCaptchaException::class)
        override fun execute(request: Request): Response {
            val httpMethod = request.httpMethod()
            val url = request.url()
            val headers = request.headers()
            val dataToSend = request.dataToSend()

            val conn = (URL(url).openConnection() as HttpURLConnection).apply {
                requestMethod = httpMethod
                connectTimeout = 12_000
                readTimeout = 20_000
                instanceFollowRedirects = true
                setRequestProperty("User-Agent", USER_AGENT)
                setRequestProperty("Accept-Language", "en-US,en;q=0.9")

                // Forward caller headers
                for ((key, values) in headers) {
                    if (values.isNotEmpty()) {
                        setRequestProperty(key, values.joinToString(", "))
                    }
                }

                // Optionally attach local YouTube WebView cookies when present
                if (url.contains("youtube.com") || url.contains("googlevideo.com")) {
                    try {
                        val existingCookie = getRequestProperty("Cookie")
                        if (existingCookie.isNullOrEmpty()) {
                            val cm = CookieManager.getInstance()
                            val ytCookie = cm.getCookie("https://www.youtube.com")
                                ?: cm.getCookie("https://m.youtube.com")
                            if (!ytCookie.isNullOrEmpty()) {
                                setRequestProperty("Cookie", ytCookie)
                            }
                        }
                    } catch (_: Exception) {}
                }

                if (dataToSend != null && dataToSend.isNotEmpty()) {
                    doOutput = true
                    outputStream.use { it.write(dataToSend) }
                }
            }

            val code = conn.responseCode
            val message = conn.responseMessage ?: ""
            if (code == 429) {
                conn.disconnect()
                throw ReCaptchaException("reCaptcha Challenge requested", url)
            }

            val stream = if (code in 200..399) conn.inputStream else conn.errorStream
            val body = stream?.use { input ->
                val buffer = ByteArray(16 * 1024)
                val out = ByteArrayOutputStream()
                var n: Int
                while (input.read(buffer).also { n = it } != -1) {
                    out.write(buffer, 0, n)
                }
                out.toString("UTF-8")
            } ?: ""

            val respHeaders = LinkedHashMap<String, List<String>>()
            for ((k, v) in conn.headerFields) {
                if (k != null && v != null) {
                    respHeaders[k] = v
                }
            }
            val latestUrl = conn.url.toString()
            conn.disconnect()

            return Response(code, message, respHeaders, body, latestUrl)
        }
    }

    fun ensureInitialized() {
        if (initialized) return
        synchronized(this) {
            if (initialized) return
            NewPipe.init(httpDownloader, Localization.DEFAULT)
            initialized = true
            Log.i(TAG, "NewPipeExtractor initialized natively on ART")
        }
    }

    data class DownloadResult(
        val file: File,
        val durationSecs: Int,
        val fileSize: Long,
        val extension: String
    )

    fun downloadAudio(
        url: String,
        stagingDir: File,
        processId: String,
        onProgress: (Double, String) -> Unit
    ): DownloadResult {
        ensureInitialized()
        Log.i(TAG, "NewPipe Pass 0: extracting stream info for $url")
        val info = try {
            StreamInfo.getInfo(ServiceList.YouTube, url)
        } catch (firstErr: Exception) {
            Log.w(TAG, "NewPipe getInfo attempt 1 failed (${firstErr.message}), retrying once...")
            Thread.sleep(600)
            StreamInfo.getInfo(ServiceList.YouTube, url)
        }
        val audioStreams = info.audioStreams
        if (audioStreams.isNullOrEmpty()) {
            throw IOException("NewPipe returned no audio streams for $url")
        }

        // Prioritize up to 3 distinct audio streams:
        // 1st: M4A closest to 128kbps (itag 140), 2nd: other M4A, 3rd: highest-bitrate WebM/Opus.
        val m4aCandidates = audioStreams
            .filter { it.format?.suffix.equals("m4a", ignoreCase = true) && !it.content.isNullOrBlank() }
            .sortedBy { kotlin.math.abs(it.averageBitrate - 128) }
        val otherCandidates = audioStreams
            .filter { !it.format?.suffix.equals("m4a", ignoreCase = true) && !it.content.isNullOrBlank() }
            .sortedByDescending { it.averageBitrate }
        val candidates: List<AudioStream> = (m4aCandidates + otherCandidates).distinctBy { it.itag }.take(3)
        if (candidates.isEmpty()) {
            throw IOException("NewPipe returned no usable audio stream URLs for $url")
        }

        onProgress(0.15, "15%")

        // Fetch local YouTube cookies (if signed in) to satisfy googlevideo.com auth checks
        val ytCookie = try {
            val cm = CookieManager.getInstance()
            cm.getCookie("https://www.youtube.com")
                ?: cm.getCookie("https://m.youtube.com")
                ?: ""
        } catch (_: Exception) {
            ""
        }

        var lastErr: Exception? = null
        for ((idx, selected) in candidates.withIndex()) {
            val streamUrl = selected.content
            if (streamUrl.isNullOrBlank()) continue
            val ext = selected.format?.suffix?.lowercase()?.ifBlank { "m4a" } ?: "m4a"
            val outFile = File(stagingDir, "$processId.$ext")
            Log.i(
                TAG,
                "NewPipe trying stream ${idx + 1}/${candidates.size}: itag=${selected.itag} ext=$ext bitrate=${selected.averageBitrate}kbps dur=${info.duration}s"
            )
            try {
                // Strategy A (FASTEST): Explicit &range=0-104857600 query param (NewPipe/ExoPlayer style).
                val separator = if (streamUrl.contains("?")) "&" else "?"
                val rangedUrl = "$streamUrl${separator}range=0-104857600"
                if (downloadDirect(rangedUrl, outFile, ytCookie, onProgress)) {
                    Log.i(TAG, "NewPipe query-range download complete: ${outFile.name} (${outFile.length()} bytes)")
                    return DownloadResult(
                        file = outFile,
                        durationSecs = info.duration.toInt().coerceAtLeast(0),
                        fileSize = outFile.length(),
                        extension = ext
                    )
                }

                // Strategy B: Fallback direct single GET
                if (downloadDirect(streamUrl, outFile, ytCookie, onProgress)) {
                    Log.i(TAG, "NewPipe direct download complete: ${outFile.name} (${outFile.length()} bytes)")
                    return DownloadResult(
                        file = outFile,
                        durationSecs = info.duration.toInt().coerceAtLeast(0),
                        fileSize = outFile.length(),
                        extension = ext
                    )
                }
            } catch (e: Exception) {
                lastErr = e
                Log.w(TAG, "NewPipe stream itag=${selected.itag} failed: ${e.message}")
            } finally {
                if (outFile.exists() && outFile.length() < 50_000L) {
                    try { outFile.delete() } catch (_: Exception) {}
                }
            }
            if (outFile.exists()) {
                try { outFile.delete() } catch (_: Exception) {}
            }
        }

        throw IOException("NewPipe could not download any of ${candidates.size} audio streams: ${lastErr?.message ?: "unknown"}")
    }

    private fun downloadDirect(
        targetUrl: String,
        outFile: File,
        ytCookie: String,
        onProgress: (Double, String) -> Unit
    ): Boolean {
        if (outFile.exists()) {
            try { outFile.delete() } catch (_: Exception) {}
        }
        val conn = (URL(targetUrl).openConnection() as HttpURLConnection).apply {
            requestMethod = "GET"
            connectTimeout = 12_000
            readTimeout = 30_000
            instanceFollowRedirects = true
            setRequestProperty("User-Agent", USER_AGENT)
            setRequestProperty("Accept", "*/*")
            setRequestProperty("Origin", "https://www.youtube.com")
            setRequestProperty("Referer", "https://www.youtube.com/")
            if (ytCookie.isNotEmpty()) {
                setRequestProperty("Cookie", ytCookie)
            }
        }
        var downloaded = 0L
        var expectedLen = -1L
        try {
            val code = conn.responseCode
            if (code !in 200..299) {
                Log.w(TAG, "NewPipe direct GET HTTP $code")
                return false
            }
            expectedLen = conn.contentLengthLong
            var lastEmit = 0L
            FileOutputStream(outFile).use { fos ->
                conn.inputStream.use { input ->
                    val buf = ByteArray(32 * 1024)
                    var n: Int
                    while (input.read(buf).also { n = it } != -1) {
                        fos.write(buf, 0, n)
                        downloaded += n
                        val now = System.currentTimeMillis()
                        if (expectedLen > 0 && now - lastEmit > 150) {
                            lastEmit = now
                            val ratio = (0.15 + (downloaded.toDouble() / expectedLen.toDouble()) * 0.80)
                                .coerceIn(0.15, 0.95)
                            onProgress(ratio, "${(ratio * 100).toInt()}%")
                        }
                    }
                }
                fos.flush()
            }
        } catch (e: Exception) {
            Log.w(TAG, "NewPipe direct GET error at $downloaded/$expectedLen bytes: ${e.message}")
            try { if (outFile.exists()) outFile.delete() } catch (_: Exception) {}
            return false
        } finally {
            conn.disconnect()
        }

        // Verify completeness when server sent Content-Length
        if (expectedLen > 0 && downloaded < expectedLen) {
            Log.w(TAG, "NewPipe incomplete stream: got $downloaded / $expectedLen bytes")
            try { if (outFile.exists()) outFile.delete() } catch (_: Exception) {}
            return false
        }
        return outFile.exists() && outFile.length() >= 50_000L
    }
}
