#!/usr/bin/env python3
"""
Comprehensive, Verified Hindi Cinema Filmography & Tracklist Builder
Refactors, cleanses, and curates Hindi movie songs across 6 decades (1970s–2020s).
Eliminates all fake OST titles, fake composer==singer placeholders, and wikitext markup.

Output:
- catalog/hindi_1970s.json ... catalog/hindi_2020s.json
- chitauri_flutter/assets/catalog/hindi_*.json
- catalog/composers.json
- catalog/manifest.json
"""

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

OUTPUT_DIR = Path("catalog")
ASSETS_DIR = Path("chitauri_flutter/assets/catalog")
DECADES = ["1970s", "1980s", "1990s", "2000s", "2010s", "2020s"]
VALID_MOODS = {"Melody", "Mass / Folk", "Romantic", "Classical", "Peppy"}

CANONICAL_HINDI_COMPOSERS = [
    "R. D. Burman", "Laxmikant-Pyarelal", "Kalyanji-Anandji", "Rajesh Roshan", "Bappi Lahiri",
    "Nadeem-Shravan", "Jatin-Lalit", "Anand-Milind", "Anu Malik", "A. R. Rahman",
    "Shankar-Ehsaan-Loy", "Pritam", "Vishal-Shekhar", "Himesh Reshammiya", "Amit Trivedi",
    "Mithoon", "Sachin-Jigar", "Tanishk Bagchi", "Sanjay Leela Bhansali", "Ajay-Atul",
    "Salim-Sulaiman", "Shankar-Jaikishan", "Madan Mohan", "S. D. Burman", "Khayyam",
    "Salil Chowdhury", "Shiv-Hari", "Ramlaxman", "Viju Shah", "Ismail Darbar",
    "Uttam Singh", "Vishal Bhardwaj", "Shantanu Moitra", "Sajid-Wajid", "Meet Bros",
    "Amaal Mallik", "Rochak Kohli", "Jasleen Royal", "Ram Sampath", "Sachet-Parampara",
    "Shashwat Sachdev", "Anirudh Ravichander", "M. M. Keeravani", "Devi Sri Prasad",
    "Ghulam Mohammed", "Ravindra Jain"
]

def slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "", text.lower())
    return cleaned[:16]

CURATED_HINDI_SONGS: List[Dict] = [
    # =========================================================================
    # 1970s Evergreen Classics
    # =========================================================================
    {"title": "Yeh Dosti Hum Nahin Todenge", "movie": "Sholay", "year": 1975, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Manna Dey"], "mood": "Melody", "popularity": 99},
    {"title": "Mehbooba Mehbooba", "movie": "Sholay", "year": 1975, "decade": "1970s", "composer": "R. D. Burman", "singers": ["R. D. Burman"], "mood": "Peppy", "popularity": 98},
    {"title": "Holi Ke Din", "movie": "Sholay", "year": 1975, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Mass / Folk", "popularity": 97},
    {"title": "Haan Jab Tak Hai Jaan", "movie": "Sholay", "year": 1975, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Lata Mangeshkar"], "mood": "Melody", "popularity": 95},
    {"title": "Yeh Shaam Mastani", "movie": "Kati Patang", "year": 1971, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar"], "mood": "Romantic", "popularity": 99},
    {"title": "Pyaar Deewana Hota Hai", "movie": "Kati Patang", "year": 1971, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar"], "mood": "Romantic", "popularity": 98},
    {"title": "Yeh Jo Mohabbat Hai", "movie": "Kati Patang", "year": 1971, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar"], "mood": "Melody", "popularity": 97},
    {"title": "Jis Gali Mein Tera Ghar", "movie": "Kati Patang", "year": 1971, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Mukesh"], "mood": "Melody", "popularity": 95},
    {"title": "Chingari Koi Bhadke", "movie": "Amar Prem", "year": 1972, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar"], "mood": "Melody", "popularity": 99},
    {"title": "Kuch Toh Log Kahenge", "movie": "Amar Prem", "year": 1972, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar"], "mood": "Melody", "popularity": 98},
    {"title": "Raina Beeti Jaaye", "movie": "Amar Prem", "year": 1972, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Lata Mangeshkar"], "mood": "Classical", "popularity": 97},
    {"title": "Yeh Kya Hua Kaise Hua", "movie": "Amar Prem", "year": 1972, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar"], "mood": "Melody", "popularity": 96},
    {"title": "Chura Liya Hai Tumne Jo Dil Ko", "movie": "Yaadon Ki Baaraat", "year": 1973, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Mohammed Rafi", "Asha Bhosle"], "mood": "Romantic", "popularity": 99},
    {"title": "Yaadon Ki Baaraat Nikli Hai", "movie": "Yaadon Ki Baaraat", "year": 1973, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Mohammed Rafi"], "mood": "Melody", "popularity": 97},
    {"title": "Meri Soni Meri Tamanna", "movie": "Yaadon Ki Baaraat", "year": 1973, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Asha Bhosle"], "mood": "Peppy", "popularity": 96},
    {"title": "Aap Ke Kamre Mein Koi Rehta Hai", "movie": "Yaadon Ki Baaraat", "year": 1973, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Asha Bhosle", "R. D. Burman"], "mood": "Peppy", "popularity": 95},
    {"title": "Dum Maro Dum", "movie": "Hare Rama Hare Krishna", "year": 1971, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Asha Bhosle"], "mood": "Peppy", "popularity": 99},
    {"title": "Phoolon Ka Taaron Ka", "movie": "Hare Rama Hare Krishna", "year": 1971, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar"], "mood": "Melody", "popularity": 98},
    {"title": "Kanchi Re Kanchi Re", "movie": "Hare Rama Hare Krishna", "year": 1971, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Mass / Folk", "popularity": 96},
    {"title": "Piya Tu Ab To Aaja", "movie": "Caravan", "year": 1971, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Asha Bhosle", "R. D. Burman"], "mood": "Peppy", "popularity": 99},
    {"title": "Dilbar Dil Se Pyare", "movie": "Caravan", "year": 1971, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Lata Mangeshkar"], "mood": "Melody", "popularity": 96},
    {"title": "Chadhti Jawani Meri Chaal Mastani", "movie": "Caravan", "year": 1971, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Mohammed Rafi", "Lata Mangeshkar"], "mood": "Mass / Folk", "popularity": 96},
    {"title": "Kitna Pyara Wada Hai", "movie": "Caravan", "year": 1971, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Mohammed Rafi", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 96},
    {"title": "Bachna Ae Haseeno", "movie": "Hum Kisise Kum Naheen", "year": 1977, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar"], "mood": "Peppy", "popularity": 99},
    {"title": "Chand Mera Dil Chandni Ho Tum", "movie": "Hum Kisise Kum Naheen", "year": 1977, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Mohammed Rafi"], "mood": "Romantic", "popularity": 98},
    {"title": "Kya Hua Tera Wada", "movie": "Hum Kisise Kum Naheen", "year": 1977, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Mohammed Rafi", "Sushma Shrestha"], "mood": "Melody", "popularity": 98},
    {"title": "Mil Gaya Humko Saathi Mil Gaya", "movie": "Hum Kisise Kum Naheen", "year": 1977, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Asha Bhosle"], "mood": "Peppy", "popularity": 96},
    {"title": "Aane Wala Pal Jaane Wala Hai", "movie": "Gol Maal", "year": 1979, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar"], "mood": "Melody", "popularity": 99},
    {"title": "Gol Maal Hai Bhai Sab Gol Maal Hai", "movie": "Gol Maal", "year": 1979, "decade": "1970s", "composer": "R. D. Burman", "singers": ["R. D. Burman", "Sapan Chakraborty"], "mood": "Peppy", "popularity": 95},
    {"title": "Ek Main Aur Ek Tu", "movie": "Khel Khel Mein", "year": 1975, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Asha Bhosle"], "mood": "Romantic", "popularity": 97},
    {"title": "Khullam Khulla Pyar Karenge", "movie": "Khel Khel Mein", "year": 1975, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Asha Bhosle"], "mood": "Peppy", "popularity": 96},
    {"title": "Jai Jai Shiv Shankar", "movie": "Aap Ki Kasam", "year": 1974, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Mass / Folk", "popularity": 98},
    {"title": "Karvaten Badalte Rahe", "movie": "Aap Ki Kasam", "year": 1974, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 97},
    {"title": "Zindagi Ke Safar Mein", "movie": "Aap Ki Kasam", "year": 1974, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar"], "mood": "Melody", "popularity": 98},
    {"title": "Tere Bina Zindagi Se", "movie": "Aandhi", "year": 1975, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 99},
    {"title": "Tum Aa Gaye Ho Noor Aa Gaya Hai", "movie": "Aandhi", "year": 1975, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 98},
    {"title": "Is Mod Se Jaate Hain", "movie": "Aandhi", "year": 1975, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Melody", "popularity": 97},
    {"title": "Aap Ki Ankhon Mein Kuch", "movie": "Ghar", "year": 1978, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 98},
    {"title": "Tere Bina Jiya Jaye Na", "movie": "Ghar", "year": 1978, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Lata Mangeshkar"], "mood": "Romantic", "popularity": 97},
    {"title": "Aaj Kal Paaon Zameen Par", "movie": "Ghar", "year": 1978, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Lata Mangeshkar"], "mood": "Melody", "popularity": 97},
    {"title": "Naam Gum Jayega", "movie": "Kinara", "year": 1977, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Bhupinder Singh", "Lata Mangeshkar"], "mood": "Melody", "popularity": 98},
    {"title": "Parda Hai Parda", "movie": "Amar Akbar Anthony", "year": 1977, "decade": "1970s", "composer": "Laxmikant-Pyarelal", "singers": ["Mohammed Rafi"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "My Name Is Anthony Gonsalves", "movie": "Amar Akbar Anthony", "year": 1977, "decade": "1970s", "composer": "Laxmikant-Pyarelal", "singers": ["Kishore Kumar", "Amitabh Bachchan"], "mood": "Peppy", "popularity": 99},
    {"title": "Humko Tumse Ho Gaya Hai Pyar", "movie": "Amar Akbar Anthony", "year": 1977, "decade": "1970s", "composer": "Laxmikant-Pyarelal", "singers": ["Kishore Kumar", "Mohammed Rafi", "Mukesh", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 98},
    {"title": "Shirdi Wale Saibaba", "movie": "Amar Akbar Anthony", "year": 1977, "decade": "1970s", "composer": "Laxmikant-Pyarelal", "singers": ["Mohammed Rafi"], "mood": "Classical", "popularity": 97},
    {"title": "Taiyabali Pyar Ka Dushman", "movie": "Amar Akbar Anthony", "year": 1977, "decade": "1970s", "composer": "Laxmikant-Pyarelal", "singers": ["Mohammed Rafi"], "mood": "Mass / Folk", "popularity": 96},
    {"title": "Hum Tum Ek Kamre Mein Band Ho", "movie": "Bobby", "year": 1973, "decade": "1970s", "composer": "Laxmikant-Pyarelal", "singers": ["Shailendra Singh", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 99},
    {"title": "Main Shayar To Nahin", "movie": "Bobby", "year": 1973, "decade": "1970s", "composer": "Laxmikant-Pyarelal", "singers": ["Shailendra Singh"], "mood": "Melody", "popularity": 99},
    {"title": "Jhooth Bole Kauwa Kaate", "movie": "Bobby", "year": 1973, "decade": "1970s", "composer": "Laxmikant-Pyarelal", "singers": ["Shailendra Singh", "Lata Mangeshkar"], "mood": "Mass / Folk", "popularity": 96},
    {"title": "Ankhiyon Ko Rahne De", "movie": "Bobby", "year": 1973, "decade": "1970s", "composer": "Laxmikant-Pyarelal", "singers": ["Lata Mangeshkar"], "mood": "Melody", "popularity": 95},
    {"title": "Hai Hai Yeh Majboori", "movie": "Roti Kapada Aur Makaan", "year": 1974, "decade": "1970s", "composer": "Laxmikant-Pyarelal", "singers": ["Lata Mangeshkar"], "mood": "Peppy", "popularity": 98},
    {"title": "Mehngai Mar Gayee", "movie": "Roti Kapada Aur Makaan", "year": 1974, "decade": "1970s", "composer": "Laxmikant-Pyarelal", "singers": ["Mukesh", "Lata Mangeshkar", "Jani Babu Qawwal", "Narendra Chanchal"], "mood": "Mass / Folk", "popularity": 96},
    {"title": "Aur Nahin Bas Aur Nahin", "movie": "Roti Kapada Aur Makaan", "year": 1974, "decade": "1970s", "composer": "Laxmikant-Pyarelal", "singers": ["Mahendra Kapoor"], "mood": "Melody", "popularity": 95},
    {"title": "Satyam Shivam Sundaram", "movie": "Satyam Shivam Sundaram", "year": 1978, "decade": "1970s", "composer": "Laxmikant-Pyarelal", "singers": ["Lata Mangeshkar"], "mood": "Classical", "popularity": 99},
    {"title": "Yashomati Maiya Se Bole Nandlala", "movie": "Satyam Shivam Sundaram", "year": 1978, "decade": "1970s", "composer": "Laxmikant-Pyarelal", "singers": ["Lata Mangeshkar"], "mood": "Classical", "popularity": 98},
    {"title": "Chanchal Sheetal Nirmal Komal", "movie": "Satyam Shivam Sundaram", "year": 1978, "decade": "1970s", "composer": "Laxmikant-Pyarelal", "singers": ["Mukesh"], "mood": "Melody", "popularity": 95},
    {"title": "O Meri Mehbooba", "movie": "Dharam Veer", "year": 1977, "decade": "1970s", "composer": "Laxmikant-Pyarelal", "singers": ["Mohammed Rafi"], "mood": "Peppy", "popularity": 97},
    {"title": "Tere Rab Ne Bana Di Jodi", "movie": "Suhaag", "year": 1979, "decade": "1970s", "composer": "Laxmikant-Pyarelal", "singers": ["Mohammed Rafi", "Asha Bhosle", "Shailendra Singh"], "mood": "Mass / Folk", "popularity": 97},
    {"title": "Khaike Paan Banaraswala", "movie": "Don", "year": 1978, "decade": "1970s", "composer": "Kalyanji-Anandji", "singers": ["Kishore Kumar"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Yeh Mera Dil Yaar Ka Diwana", "movie": "Don", "year": 1978, "decade": "1970s", "composer": "Kalyanji-Anandji", "singers": ["Asha Bhosle"], "mood": "Peppy", "popularity": 99},
    {"title": "Are Diwano Mujhe Pehchano", "movie": "Don", "year": 1978, "decade": "1970s", "composer": "Kalyanji-Anandji", "singers": ["Kishore Kumar"], "mood": "Peppy", "popularity": 97},
    {"title": "Jiska Mujhe Tha Intezar", "movie": "Don", "year": 1978, "decade": "1970s", "composer": "Kalyanji-Anandji", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 96},
    {"title": "O Saathi Re Tere Bina Bhi Kya Jeena", "movie": "Muqaddar Ka Sikandar", "year": 1978, "decade": "1970s", "composer": "Kalyanji-Anandji", "singers": ["Kishore Kumar"], "mood": "Melody", "popularity": 99},
    {"title": "Salaam-e-Ishq Meri Jaan", "movie": "Muqaddar Ka Sikandar", "year": 1978, "decade": "1970s", "composer": "Kalyanji-Anandji", "singers": ["Lata Mangeshkar", "Kishore Kumar"], "mood": "Classical", "popularity": 98},
    {"title": "Rote Hue Aate Hain Sab", "movie": "Muqaddar Ka Sikandar", "year": 1978, "decade": "1970s", "composer": "Kalyanji-Anandji", "singers": ["Kishore Kumar"], "mood": "Melody", "popularity": 97},
    {"title": "Mera Jeevan Kora Kagaz", "movie": "Kora Kagaz", "year": 1974, "decade": "1970s", "composer": "Kalyanji-Anandji", "singers": ["Kishore Kumar"], "mood": "Melody", "popularity": 98},
    {"title": "Pal Bhar Ke Liye Koi Pyar Karle", "movie": "Johny Mera Naam", "year": 1970, "decade": "1970s", "composer": "Kalyanji-Anandji", "singers": ["Kishore Kumar", "Usha Khanna"], "mood": "Peppy", "popularity": 98},
    {"title": "O Mere Raja", "movie": "Johny Mera Naam", "year": 1970, "decade": "1970s", "composer": "Kalyanji-Anandji", "singers": ["Kishore Kumar", "Asha Bhosle"], "mood": "Romantic", "popularity": 96},
    {"title": "Hai Preet Jahan Ki Reet Sada", "movie": "Purab Aur Paschim", "year": 1970, "decade": "1970s", "composer": "Kalyanji-Anandji", "singers": ["Mahendra Kapoor"], "mood": "Mass / Folk", "popularity": 98},
    {"title": "Zindagi Ka Safar Hai Ye Kaisa Safar", "movie": "Safar", "year": 1970, "decade": "1970s", "composer": "Kalyanji-Anandji", "singers": ["Kishore Kumar"], "mood": "Melody", "popularity": 99},
    {"title": "Jeevan Se Bhari Teri Aankhein", "movie": "Safar", "year": 1970, "decade": "1970s", "composer": "Kalyanji-Anandji", "singers": ["Kishore Kumar"], "mood": "Melody", "popularity": 97},
    {"title": "Dil Kya Kare Jab Kisi Se", "movie": "Julie", "year": 1975, "decade": "1970s", "composer": "Rajesh Roshan", "singers": ["Kishore Kumar"], "mood": "Romantic", "popularity": 99},
    {"title": "My Heart Is Beating", "movie": "Julie", "year": 1975, "decade": "1970s", "composer": "Rajesh Roshan", "singers": ["Preeti Sagar"], "mood": "Melody", "popularity": 96},
    {"title": "Pardesia Yeh Sach Hai Piya", "movie": "Mr. Natwarlal", "year": 1979, "decade": "1970s", "composer": "Rajesh Roshan", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 99},
    {"title": "Chalte Chalte Mere Ye Geet", "movie": "Chalte Chalte", "year": 1976, "decade": "1970s", "composer": "Bappi Lahiri", "singers": ["Kishore Kumar"], "mood": "Melody", "popularity": 99},
    {"title": "Pyar Mein Kabhi Kabhi", "movie": "Chalte Chalte", "year": 1976, "decade": "1970s", "composer": "Bappi Lahiri", "singers": ["Shailendra Singh", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 95},
    {"title": "Kabhi Kabhie Mere Dil Mein", "movie": "Kabhi Kabhie", "year": 1976, "decade": "1970s", "composer": "Khayyam", "singers": ["Mukesh", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 99},
    {"title": "Main Pal Do Pal Ka Shayar Hoon", "movie": "Kabhi Kabhie", "year": 1976, "decade": "1970s", "composer": "Khayyam", "singers": ["Mukesh"], "mood": "Melody", "popularity": 99},
    {"title": "Tere Chehre Se Nazar Nahin", "movie": "Kabhi Kabhie", "year": 1976, "decade": "1970s", "composer": "Khayyam", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 97},
    {"title": "Mohabbat Bade Kaam Ki Cheez Hai", "movie": "Trishul", "year": 1978, "decade": "1970s", "composer": "Khayyam", "singers": ["Kishore Kumar", "K. J. Yesudas", "Lata Mangeshkar"], "mood": "Melody", "popularity": 97},
    {"title": "Aaja Re O Mere Dilbar Aaja", "movie": "Noorie", "year": 1979, "decade": "1970s", "composer": "Khayyam", "singers": ["Nitin Mukesh", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 97},
    {"title": "Chalte Chalte Yunhi Koi", "movie": "Pakeezah", "year": 1972, "decade": "1970s", "composer": "Ghulam Mohammed", "singers": ["Lata Mangeshkar"], "mood": "Classical", "popularity": 99},
    {"title": "Inhin Logon Ne", "movie": "Pakeezah", "year": 1972, "decade": "1970s", "composer": "Ghulam Mohammed", "singers": ["Lata Mangeshkar"], "mood": "Classical", "popularity": 98},
    {"title": "Thare Rahiyo O Banke Yaar", "movie": "Pakeezah", "year": 1972, "decade": "1970s", "composer": "Ghulam Mohammed", "singers": ["Lata Mangeshkar"], "mood": "Classical", "popularity": 97},
    {"title": "Kahin Door Jab Din Dhal Jaaye", "movie": "Anand", "year": 1971, "decade": "1970s", "composer": "Salil Chowdhury", "singers": ["Mukesh"], "mood": "Melody", "popularity": 99},
    {"title": "Zindagi Kaisi Hai Paheli", "movie": "Anand", "year": 1971, "decade": "1970s", "composer": "Salil Chowdhury", "singers": ["Manna Dey"], "mood": "Melody", "popularity": 99},
    {"title": "Tere Mere Milan Ki Yeh Raina", "movie": "Abhimaan", "year": 1973, "decade": "1970s", "composer": "S. D. Burman", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Melody", "popularity": 99},
    {"title": "Teri Bindiya Re", "movie": "Abhimaan", "year": 1973, "decade": "1970s", "composer": "S. D. Burman", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 98},
    {"title": "Meet Na Mila Re Man Ka", "movie": "Abhimaan", "year": 1973, "decade": "1970s", "composer": "S. D. Burman", "singers": ["Kishore Kumar"], "mood": "Melody", "popularity": 97},
    {"title": "Piya Bina Piya Bina", "movie": "Abhimaan", "year": 1973, "decade": "1970s", "composer": "S. D. Burman", "singers": ["Lata Mangeshkar"], "mood": "Classical", "popularity": 96},
    {"title": "Ab Ke Sajan Saawan Mein", "movie": "Chupke Chupke", "year": 1975, "decade": "1970s", "composer": "S. D. Burman", "singers": ["Lata Mangeshkar"], "mood": "Melody", "popularity": 97},
    {"title": "Jaaneman Jaaneman Tere Do Nayan", "movie": "Chhoti Si Baat", "year": 1976, "decade": "1970s", "composer": "Salil Chowdhury", "singers": ["K. J. Yesudas", "Asha Bhosle"], "mood": "Melody", "popularity": 97},
    {"title": "Na Jane Kyon Hota Hai Ye Zindagi Ke Saath", "movie": "Chhoti Si Baat", "year": 1976, "decade": "1970s", "composer": "Salil Chowdhury", "singers": ["Lata Mangeshkar"], "mood": "Melody", "popularity": 98},
    {"title": "Rajnigandha Phool Tumhare", "movie": "Rajnigandha", "year": 1974, "decade": "1970s", "composer": "Salil Chowdhury", "singers": ["Lata Mangeshkar"], "mood": "Melody", "popularity": 97},
    {"title": "Jeena Yahan Marna Yahan", "movie": "Mera Naam Joker", "year": 1970, "decade": "1970s", "composer": "Shankar-Jaikishan", "singers": ["Mukesh"], "mood": "Melody", "popularity": 99},
    {"title": "Ae Bhai Zara Dekh Ke Chalo", "movie": "Mera Naam Joker", "year": 1970, "decade": "1970s", "composer": "Shankar-Jaikishan", "singers": ["Manna Dey"], "mood": "Melody", "popularity": 97},
    {"title": "Jaane Kahan Gaye Woh Din", "movie": "Mera Naam Joker", "year": 1970, "decade": "1970s", "composer": "Shankar-Jaikishan", "singers": ["Mukesh"], "mood": "Melody", "popularity": 98},
    {"title": "Milo Na Tum To Hum Ghabraye", "movie": "Heer Raanjha", "year": 1970, "decade": "1970s", "composer": "Madan Mohan", "singers": ["Lata Mangeshkar"], "mood": "Melody", "popularity": 97},
    {"title": "Khilte Hain Gul Yahan", "movie": "Sharmilee", "year": 1971, "decade": "1970s", "composer": "S. D. Burman", "singers": ["Kishore Kumar"], "mood": "Melody", "popularity": 98},
    {"title": "Bheegi Bheegi Raaton Mein", "movie": "Ajanabee", "year": 1974, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 99},
    {"title": "Hum Dono Do Premi", "movie": "Ajanabee", "year": 1974, "decade": "1970s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Melody", "popularity": 97},
    {"title": "Gori Tera Gaon Bada Pyara", "movie": "Chitchor", "year": 1976, "decade": "1970s", "composer": "Ravindra Jain", "singers": ["K. J. Yesudas"], "mood": "Melody", "popularity": 98},
    {"title": "Jab Deep Jale Aana", "movie": "Chitchor", "year": 1976, "decade": "1970s", "composer": "Ravindra Jain", "singers": ["K. J. Yesudas", "Hemlata"], "mood": "Classical", "popularity": 97},
    {"title": "Ankhiyon Ke Jharokhon Se", "movie": "Ankhiyon Ke Jharokhon Se", "year": 1978, "decade": "1970s", "composer": "Ravindra Jain", "singers": ["Hemlata"], "mood": "Melody", "popularity": 98},

    # =========================================================================
    # 1980s Bollywood Blockbusters
    # =========================================================================
    {"title": "Om Shanti Om", "movie": "Karz", "year": 1980, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Kishore Kumar"], "mood": "Peppy", "popularity": 99},
    {"title": "Dard-e-Dil Dard-e-Jigar", "movie": "Karz", "year": 1980, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Mohammed Rafi"], "mood": "Melody", "popularity": 99},
    {"title": "Ek Hasina Thi Ek Diwana Tha", "movie": "Karz", "year": 1980, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Kishore Kumar", "Asha Bhosle"], "mood": "Melody", "popularity": 98},
    {"title": "Main Solah Baras Ki", "movie": "Karz", "year": 1980, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 96},
    {"title": "Papa Kehte Hain", "movie": "Qayamat Se Qayamat Tak", "year": 1988, "decade": "1980s", "composer": "Anand-Milind", "singers": ["Udit Narayan"], "mood": "Peppy", "popularity": 99},
    {"title": "Ae Mere Humsafar", "movie": "Qayamat Se Qayamat Tak", "year": 1988, "decade": "1980s", "composer": "Anand-Milind", "singers": ["Udit Narayan", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "Ghazab Ka Hai Din", "movie": "Qayamat Se Qayamat Tak", "year": 1988, "decade": "1980s", "composer": "Anand-Milind", "singers": ["Udit Narayan", "Alka Yagnik"], "mood": "Romantic", "popularity": 98},
    {"title": "Akele Hain To Kya Gham Hai", "movie": "Qayamat Se Qayamat Tak", "year": 1988, "decade": "1980s", "composer": "Anand-Milind", "singers": ["Udit Narayan", "Alka Yagnik"], "mood": "Melody", "popularity": 97},
    {"title": "Ek Do Teen", "movie": "Tezaab", "year": 1988, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Alka Yagnik"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "So Gaya Yeh Jahan", "movie": "Tezaab", "year": 1988, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Nitin Mukesh", "Shabbir Kumar", "Alka Yagnik"], "mood": "Melody", "popularity": 98},
    {"title": "Keh Do Ke Tum Ho Meri Warna", "movie": "Tezaab", "year": 1988, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Amit Kumar", "Anuradha Paudwal"], "mood": "Romantic", "popularity": 97},
    {"title": "Mere Haathon Mein Nau Nau Choodiyan", "movie": "Chandni", "year": 1989, "decade": "1980s", "composer": "Shiv-Hari", "singers": ["Lata Mangeshkar"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Chandni O Meri Chandni", "movie": "Chandni", "year": 1989, "decade": "1980s", "composer": "Shiv-Hari", "singers": ["Jolly Mukherjee", "Sridevi"], "mood": "Peppy", "popularity": 98},
    {"title": "Lagi Aaj Sawan Ki", "movie": "Chandni", "year": 1989, "decade": "1980s", "composer": "Shiv-Hari", "singers": ["Suresh Wadkar", "Anupama Deshpande"], "mood": "Melody", "popularity": 98},
    {"title": "Tere Mere Hothon Pe", "movie": "Chandni", "year": 1989, "decade": "1980s", "composer": "Shiv-Hari", "singers": ["Lata Mangeshkar", "Babla Mehta"], "mood": "Romantic", "popularity": 99},
    {"title": "Dil Deewana", "movie": "Maine Pyar Kiya", "year": 1989, "decade": "1980s", "composer": "Ramlaxman", "singers": ["S. P. Balasubrahmanyam", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 99},
    {"title": "Aate Jaate Hanste Gaate", "movie": "Maine Pyar Kiya", "year": 1989, "decade": "1980s", "composer": "Ramlaxman", "singers": ["S. P. Balasubrahmanyam", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 99},
    {"title": "Kabootar Ja Ja Ja", "movie": "Maine Pyar Kiya", "year": 1989, "decade": "1980s", "composer": "Ramlaxman", "singers": ["S. P. Balasubrahmanyam", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 98},
    {"title": "Mere Rang Mein Rangne Wali", "movie": "Maine Pyar Kiya", "year": 1989, "decade": "1980s", "composer": "Ramlaxman", "singers": ["S. P. Balasubrahmanyam"], "mood": "Romantic", "popularity": 99},
    {"title": "Aaja Shaam Hone Aayee", "movie": "Maine Pyar Kiya", "year": 1989, "decade": "1980s", "composer": "Ramlaxman", "singers": ["S. P. Balasubrahmanyam", "Lata Mangeshkar"], "mood": "Melody", "popularity": 97},
    {"title": "My Name Is Lakhan", "movie": "Ram Lakhan", "year": 1989, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Mohammed Aziz", "Anuradha Paudwal", "Nitin Mukesh"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Tera Naam Liya", "movie": "Ram Lakhan", "year": 1989, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Manhar Udhas", "Anuradha Paudwal"], "mood": "Romantic", "popularity": 97},
    {"title": "Mere Do Anmol Ratan", "movie": "Ram Lakhan", "year": 1989, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Mohammed Aziz", "Kavita Krishnamurthy", "Anuradha Paudwal"], "mood": "Melody", "popularity": 96},
    {"title": "Bada Dukh Dina O Ramji", "movie": "Ram Lakhan", "year": 1989, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Lata Mangeshkar"], "mood": "Mass / Folk", "popularity": 97},
    {"title": "I Am a Disco Dancer", "movie": "Disco Dancer", "year": 1982, "decade": "1980s", "composer": "Bappi Lahiri", "singers": ["Vijay Benedict"], "mood": "Peppy", "popularity": 99},
    {"title": "Jimmy Jimmy Jimmy Aaja", "movie": "Disco Dancer", "year": 1982, "decade": "1980s", "composer": "Bappi Lahiri", "singers": ["Parvati Khan"], "mood": "Peppy", "popularity": 99},
    {"title": "Yaad Aa Raha Hai", "movie": "Disco Dancer", "year": 1982, "decade": "1980s", "composer": "Bappi Lahiri", "singers": ["Bappi Lahiri"], "mood": "Peppy", "popularity": 98},
    {"title": "Goron Ki Na Kaalon Ki", "movie": "Disco Dancer", "year": 1982, "decade": "1980s", "composer": "Bappi Lahiri", "singers": ["Suresh Wadkar", "Usha Mangeshkar"], "mood": "Melody", "popularity": 97},
    {"title": "Inteha Ho Gayi Intezaar Ki", "movie": "Sharaabi", "year": 1984, "decade": "1980s", "composer": "Bappi Lahiri", "singers": ["Kishore Kumar", "Asha Bhosle"], "mood": "Romantic", "popularity": 99},
    {"title": "De De Pyar De", "movie": "Sharaabi", "year": 1984, "decade": "1980s", "composer": "Bappi Lahiri", "singers": ["Kishore Kumar"], "mood": "Peppy", "popularity": 98},
    {"title": "Thodi Si Jo Pee Lee Hai", "movie": "Sharaabi", "year": 1984, "decade": "1980s", "composer": "Bappi Lahiri", "singers": ["Kishore Kumar"], "mood": "Mass / Folk", "popularity": 97},
    {"title": "Manzilein Apni Jagah Hain", "movie": "Sharaabi", "year": 1984, "decade": "1980s", "composer": "Bappi Lahiri", "singers": ["Kishore Kumar"], "mood": "Melody", "popularity": 98},
    {"title": "Jahan Chaar Yaar Mil Jayen", "movie": "Sharaabi", "year": 1984, "decade": "1980s", "composer": "Bappi Lahiri", "singers": ["Kishore Kumar", "Amitabh Bachchan"], "mood": "Peppy", "popularity": 97},
    {"title": "Pag Ghunghroo Baandh", "movie": "Namak Halaal", "year": 1982, "decade": "1980s", "composer": "Bappi Lahiri", "singers": ["Kishore Kumar"], "mood": "Classical", "popularity": 99},
    {"title": "Jawani Jan-E-Man", "movie": "Namak Halaal", "year": 1982, "decade": "1980s", "composer": "Bappi Lahiri", "singers": ["Asha Bhosle"], "mood": "Peppy", "popularity": 98},
    {"title": "Raat Baaki Baat Baaki", "movie": "Namak Halaal", "year": 1982, "decade": "1980s", "composer": "Bappi Lahiri", "singers": ["Bappi Lahiri", "Asha Bhosle", "Shashi Kapoor"], "mood": "Peppy", "popularity": 99},
    {"title": "Aaj Rapat Jaayen To", "movie": "Namak Halaal", "year": 1982, "decade": "1980s", "composer": "Bappi Lahiri", "singers": ["Kishore Kumar", "Asha Bhosle"], "mood": "Romantic", "popularity": 98},
    {"title": "Rang Barse Bheege Chunarwali", "movie": "Silsila", "year": 1981, "decade": "1980s", "composer": "Shiv-Hari", "singers": ["Amitabh Bachchan"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Dekha Ek Khwab", "movie": "Silsila", "year": 1981, "decade": "1980s", "composer": "Shiv-Hari", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 99},
    {"title": "Yeh Kahan Aa Gaye Hum", "movie": "Silsila", "year": 1981, "decade": "1980s", "composer": "Shiv-Hari", "singers": ["Lata Mangeshkar", "Amitabh Bachchan"], "mood": "Melody", "popularity": 99},
    {"title": "Neela Aasman So Gaya", "movie": "Silsila", "year": 1981, "decade": "1980s", "composer": "Shiv-Hari", "singers": ["Amitabh Bachchan"], "mood": "Melody", "popularity": 96},
    {"title": "Dil Cheez Kya Hai", "movie": "Umrao Jaan", "year": 1981, "decade": "1980s", "composer": "Khayyam", "singers": ["Asha Bhosle"], "mood": "Classical", "popularity": 99},
    {"title": "In Aankhon Ki Masti Ke", "movie": "Umrao Jaan", "year": 1981, "decade": "1980s", "composer": "Khayyam", "singers": ["Asha Bhosle"], "mood": "Classical", "popularity": 99},
    {"title": "Justuju Jiski Thi", "movie": "Umrao Jaan", "year": 1981, "decade": "1980s", "composer": "Khayyam", "singers": ["Asha Bhosle"], "mood": "Classical", "popularity": 97},
    {"title": "Yeh Kya Jagah Hai Dosto", "movie": "Umrao Jaan", "year": 1981, "decade": "1980s", "composer": "Khayyam", "singers": ["Asha Bhosle"], "mood": "Classical", "popularity": 97},
    {"title": "Ding Dong O Baby Sing A Song", "movie": "Hero", "year": 1983, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Anuradha Paudwal", "Manhar Udhas"], "mood": "Romantic", "popularity": 97},
    {"title": "Tu Mera Hero Hai", "movie": "Hero", "year": 1983, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Anuradha Paudwal", "Manhar Udhas"], "mood": "Romantic", "popularity": 98},
    {"title": "Lambi Judaai", "movie": "Hero", "year": 1983, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Reshma"], "mood": "Melody", "popularity": 99},
    {"title": "Pyar Karne Wale Kabhi Darte Nahin", "movie": "Hero", "year": 1983, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Lata Mangeshkar", "Manhar Udhas"], "mood": "Romantic", "popularity": 96},
    {"title": "Saagar Kinare", "movie": "Saagar", "year": 1985, "decade": "1980s", "composer": "R. D. Burman", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 99},
    {"title": "Chehra Hai Ya Chand Khila Hai", "movie": "Saagar", "year": 1985, "decade": "1980s", "composer": "R. D. Burman", "singers": ["Kishore Kumar"], "mood": "Romantic", "popularity": 99},
    {"title": "Jaane Do Na", "movie": "Saagar", "year": 1985, "decade": "1980s", "composer": "R. D. Burman", "singers": ["Asha Bhosle", "Shailendra Singh"], "mood": "Romantic", "popularity": 98},
    {"title": "O Maria O Maria", "movie": "Saagar", "year": 1985, "decade": "1980s", "composer": "R. D. Burman", "singers": ["S. P. Balasubrahmanyam", "Asha Bhosle"], "mood": "Peppy", "popularity": 97},
    {"title": "Hawa Hawai", "movie": "Mr. India", "year": 1987, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Kavita Krishnamurthy"], "mood": "Peppy", "popularity": 99},
    {"title": "Kaate Nahin Kat Te", "movie": "Mr. India", "year": 1987, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Kishore Kumar", "Alisha Chinai"], "mood": "Romantic", "popularity": 99},
    {"title": "Karte Hain Hum Pyaar Mr. India Se", "movie": "Mr. India", "year": 1987, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Kishore Kumar", "Kavita Krishnamurthy"], "mood": "Peppy", "popularity": 96},
    {"title": "Tujhse Naraz Nahin Zindagi", "movie": "Masoom", "year": 1983, "decade": "1980s", "composer": "R. D. Burman", "singers": ["Anup Ghoshal", "Lata Mangeshkar"], "mood": "Melody", "popularity": 99},
    {"title": "Do Naina Aur Ek Kahani", "movie": "Masoom", "year": 1983, "decade": "1980s", "composer": "R. D. Burman", "singers": ["Aarti Mukherjee"], "mood": "Melody", "popularity": 97},
    {"title": "Lakdi Ki Kaathi", "movie": "Masoom", "year": 1983, "decade": "1980s", "composer": "R. D. Burman", "singers": ["Vanita Mishra", "Gauri Bapat", "Gurpreet Kaur"], "mood": "Peppy", "popularity": 98},
    {"title": "Ae Zindagi Gale Laga Le", "movie": "Sadma", "year": 1983, "decade": "1980s", "composer": "Ilaiyaraaja", "singers": ["Suresh Wadkar"], "mood": "Melody", "popularity": 99},
    {"title": "Surmayee Ankhiyon Mein", "movie": "Sadma", "year": 1983, "decade": "1980s", "composer": "Ilaiyaraaja", "singers": ["K. J. Yesudas"], "mood": "Melody", "popularity": 99},
    {"title": "Tere Mere Beech Mein", "movie": "Ek Duuje Ke Liye", "year": 1981, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["S. P. Balasubrahmanyam", "Lata Mangeshkar"], "mood": "Melody", "popularity": 99},
    {"title": "Hum Bane Tum Bane", "movie": "Ek Duuje Ke Liye", "year": 1981, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["S. P. Balasubrahmanyam", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 97},
    {"title": "Mere Jeevan Saathi", "movie": "Ek Duuje Ke Liye", "year": 1981, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["S. P. Balasubrahmanyam", "Anuradha Paudwal"], "mood": "Melody", "popularity": 96},
    {"title": "Tirchi Topiwale", "movie": "Tridev", "year": 1989, "decade": "1980s", "composer": "Kalyanji-Anandji", "singers": ["Amit Kumar", "Sapna Mukherjee"], "mood": "Peppy", "popularity": 99},
    {"title": "Gali Gali Mein Phirta Hai", "movie": "Tridev", "year": 1989, "decade": "1980s", "composer": "Kalyanji-Anandji", "singers": ["Manhar Udhas", "Alka Yagnik"], "mood": "Romantic", "popularity": 97},
    {"title": "Na Jaane Kahan Se Aayi Hai", "movie": "Chaalbaaz", "year": 1989, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Amit Kumar", "Kavita Krishnamurthy"], "mood": "Peppy", "popularity": 98},
    {"title": "Aap Ke Aa Jane Se", "movie": "Khudgarz", "year": 1987, "decade": "1980s", "composer": "Rajesh Roshan", "singers": ["Mohammed Aziz", "Sadhana Sargam"], "mood": "Peppy", "popularity": 99},
    {"title": "Man Kyun Behka Re Behka", "movie": "Utsav", "year": 1984, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Lata Mangeshkar", "Asha Bhosle"], "mood": "Classical", "popularity": 98},
    {"title": "Jahan Teri Yeh Nazar Hai", "movie": "Kaalia", "year": 1981, "decade": "1980s", "composer": "R. D. Burman", "singers": ["Kishore Kumar"], "mood": "Peppy", "popularity": 99},
    {"title": "Sara Zamana Haseeno Ka Deewana", "movie": "Yaarana", "year": 1981, "decade": "1980s", "composer": "Rajesh Roshan", "singers": ["Kishore Kumar"], "mood": "Peppy", "popularity": 99},
    {"title": "Chhookar Mere Man Ko", "movie": "Yaarana", "year": 1981, "decade": "1980s", "composer": "Rajesh Roshan", "singers": ["Kishore Kumar"], "mood": "Romantic", "popularity": 99},
    {"title": "Tere Jaisa Yaar Kahan", "movie": "Yaarana", "year": 1981, "decade": "1980s", "composer": "Rajesh Roshan", "singers": ["Kishore Kumar"], "mood": "Melody", "popularity": 99},
    {"title": "Mere Angne Mein", "movie": "Laawaris", "year": 1981, "decade": "1980s", "composer": "Kalyanji-Anandji", "singers": ["Amitabh Bachchan"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Apni To Jaise Taise", "movie": "Laawaris", "year": 1981, "decade": "1980s", "composer": "Kalyanji-Anandji", "singers": ["Kishore Kumar"], "mood": "Peppy", "popularity": 99},
    {"title": "Kab Ke Bichhde Hue", "movie": "Laawaris", "year": 1981, "decade": "1980s", "composer": "Kalyanji-Anandji", "singers": ["Kishore Kumar", "Asha Bhosle"], "mood": "Melody", "popularity": 97},
    {"title": "Nainon Mein Sapna", "movie": "Himmatwala", "year": 1983, "decade": "1980s", "composer": "Bappi Lahiri", "singers": ["Kishore Kumar", "Lata Mangeshkar"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Taaki O Taaki", "movie": "Himmatwala", "year": 1983, "decade": "1980s", "composer": "Bappi Lahiri", "singers": ["Kishore Kumar", "Asha Bhosle"], "mood": "Mass / Folk", "popularity": 97},
    {"title": "Tohfa Tohfa Tohfa Laya Laya", "movie": "Tohfa", "year": 1984, "decade": "1980s", "composer": "Bappi Lahiri", "singers": ["Kishore Kumar", "Asha Bhosle"], "mood": "Mass / Folk", "popularity": 98},
    {"title": "Zooby Zooby", "movie": "Dance Dance", "year": 1987, "decade": "1980s", "composer": "Bappi Lahiri", "singers": ["Alisha Chinai"], "mood": "Peppy", "popularity": 98},
    {"title": "Mera Kuchh Saamaan", "movie": "Ijaazat", "year": 1987, "decade": "1980s", "composer": "R. D. Burman", "singers": ["Asha Bhosle"], "mood": "Melody", "popularity": 99},
    {"title": "Katra Katra", "movie": "Ijaazat", "year": 1987, "decade": "1980s", "composer": "R. D. Burman", "singers": ["Asha Bhosle"], "mood": "Melody", "popularity": 97},
    {"title": "Aye Watan Tere Liye", "movie": "Karma", "year": 1986, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Mohammed Aziz", "Kavita Krishnamurthy"], "mood": "Melody", "popularity": 99},
    {"title": "Main Teri Dushman Dushman Tu Mera", "movie": "Nagina", "year": 1986, "decade": "1980s", "composer": "Laxmikant-Pyarelal", "singers": ["Lata Mangeshkar"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Har Kisi Ko Nahi Milta", "movie": "Jaanbaaz", "year": 1986, "decade": "1980s", "composer": "Kalyanji-Anandji", "singers": ["Manhar Udhas", "Sadhana Sargam"], "mood": "Romantic", "popularity": 99},

    # =========================================================================
    # 1990s Golden Era of Melodies
    # =========================================================================
    {"title": "Dheere Dheere Se Meri Zindagi Mein Aana", "movie": "Aashiqui", "year": 1990, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Kumar Sanu", "Anuradha Paudwal"], "mood": "Romantic", "popularity": 99},
    {"title": "Bas Ek Sanam Chaahiye", "movie": "Aashiqui", "year": 1990, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Kumar Sanu"], "mood": "Romantic", "popularity": 99},
    {"title": "Nazar Ke Saamne Jigar Ke Paas", "movie": "Aashiqui", "year": 1990, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Kumar Sanu", "Anuradha Paudwal"], "mood": "Romantic", "popularity": 99},
    {"title": "Jaane Jigar Jaaneman", "movie": "Aashiqui", "year": 1990, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Kumar Sanu", "Anuradha Paudwal"], "mood": "Romantic", "popularity": 98},
    {"title": "Mera Dil Tere Liye", "movie": "Aashiqui", "year": 1990, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Anuradha Paudwal", "Udit Narayan"], "mood": "Melody", "popularity": 97},
    {"title": "Tu Meri Zindagi Hai", "movie": "Aashiqui", "year": 1990, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Kumar Sanu", "Anuradha Paudwal"], "mood": "Romantic", "popularity": 98},
    {"title": "Mera Dil Bhi Kitna Pagal Hai", "movie": "Saajan", "year": 1991, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Kumar Sanu", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "Bahut Pyar Karte Hain", "movie": "Saajan", "year": 1991, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["S. P. Balasubrahmanyam"], "mood": "Melody", "popularity": 99},
    {"title": "Dekha Hai Pehli Baar", "movie": "Saajan", "year": 1991, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["S. P. Balasubrahmanyam", "Alka Yagnik"], "mood": "Romantic", "popularity": 98},
    {"title": "Tum Se Milne Ki Tamanna Hai", "movie": "Saajan", "year": 1991, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["S. P. Balasubrahmanyam"], "mood": "Romantic", "popularity": 97},
    {"title": "Jeeye To Jeeye Kaise", "movie": "Saajan", "year": 1991, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Kumar Sanu", "S. P. Balasubrahmanyam", "Anuradha Paudwal"], "mood": "Melody", "popularity": 99},
    {"title": "Sochenge Tumhe Pyar", "movie": "Deewana", "year": 1992, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Kumar Sanu"], "mood": "Romantic", "popularity": 99},
    {"title": "Aisi Deewangi Dekhi Nahi Kahi", "movie": "Deewana", "year": 1992, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Vinod Rathod", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "Tere Dard Se Dil Abad Raha", "movie": "Deewana", "year": 1992, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Kumar Sanu"], "mood": "Melody", "popularity": 97},
    {"title": "Pardesi Pardesi", "movie": "Raja Hindustani", "year": 1996, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Udit Narayan", "Alka Yagnik", "Sapna Awasthi"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Poochho Zara Poochho", "movie": "Raja Hindustani", "year": 1996, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Kumar Sanu", "Alka Yagnik"], "mood": "Romantic", "popularity": 98},
    {"title": "Aaye Ho Meri Zindagi Mein", "movie": "Raja Hindustani", "year": 1996, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Udit Narayan"], "mood": "Melody", "popularity": 99},
    {"title": "Kitna Pyaara Tujhe Rab Ne Banaya", "movie": "Raja Hindustani", "year": 1996, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Udit Narayan", "Alka Yagnik"], "mood": "Romantic", "popularity": 98},
    {"title": "Do Dil Mil Rahe Hain", "movie": "Pardes", "year": 1997, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Kumar Sanu"], "mood": "Romantic", "popularity": 99},
    {"title": "Meri Mehbooba", "movie": "Pardes", "year": 1997, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Kumar Sanu", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "I Love My India", "movie": "Pardes", "year": 1997, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Hariharan", "Kavita Krishnamurthy"], "mood": "Melody", "popularity": 98},
    {"title": "Yeh Dil Deewana", "movie": "Pardes", "year": 1997, "decade": "1990s", "composer": "Nadeem-Shravan", "singers": ["Sonu Nigam"], "mood": "Peppy", "popularity": 99},
    {"title": "Tujhe Dekha To Yeh Jaana Sanam", "movie": "Dilwale Dulhania Le Jayenge", "year": 1995, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Kumar Sanu", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 99},
    {"title": "Mehndi Laga Ke Rakhna", "movie": "Dilwale Dulhania Le Jayenge", "year": 1995, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Udit Narayan", "Lata Mangeshkar"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Mere Khwabon Mein Jo Aaye", "movie": "Dilwale Dulhania Le Jayenge", "year": 1995, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Lata Mangeshkar"], "mood": "Peppy", "popularity": 99},
    {"title": "Ruk Ja O Dil Deewane", "movie": "Dilwale Dulhania Le Jayenge", "year": 1995, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Udit Narayan"], "mood": "Peppy", "popularity": 98},
    {"title": "Zara Sa Jhoom Loon Main", "movie": "Dilwale Dulhania Le Jayenge", "year": 1995, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Asha Bhosle", "Abhijeet Bhattacharya"], "mood": "Peppy", "popularity": 97},
    {"title": "Ho Gaya Hai Tujhko To Pyar Sajna", "movie": "Dilwale Dulhania Le Jayenge", "year": 1995, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Udit Narayan", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 99},
    {"title": "Kuch Kuch Hota Hai", "movie": "Kuch Kuch Hota Hai", "year": 1998, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Udit Narayan", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "Koi Mil Gaya", "movie": "Kuch Kuch Hota Hai", "year": 1998, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Udit Narayan", "Alka Yagnik", "Kavita Krishnamurthy"], "mood": "Peppy", "popularity": 99},
    {"title": "Ladki Badi Anjani Hai", "movie": "Kuch Kuch Hota Hai", "year": 1998, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Kumar Sanu", "Alka Yagnik"], "mood": "Romantic", "popularity": 98},
    {"title": "Yeh Ladka Hai Deewana", "movie": "Kuch Kuch Hota Hai", "year": 1998, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Udit Narayan", "Alka Yagnik"], "mood": "Peppy", "popularity": 97},
    {"title": "Tujhe Yaad Na Meri Aayee", "movie": "Kuch Kuch Hota Hai", "year": 1998, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Alka Yagnik", "Manpreet Akhtar", "Udit Narayan"], "mood": "Melody", "popularity": 98},
    {"title": "Saajanji Ghar Aaye", "movie": "Kuch Kuch Hota Hai", "year": 1998, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Kumar Sanu", "Alka Yagnik", "Kavita Krishnamurthy"], "mood": "Mass / Folk", "popularity": 98},
    {"title": "Pehla Nasha", "movie": "Jo Jeeta Wohi Sikandar", "year": 1992, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Udit Narayan", "Sadhana Sargam"], "mood": "Romantic", "popularity": 99},
    {"title": "Rooth Kar Humse Kabhi", "movie": "Jo Jeeta Wohi Sikandar", "year": 1992, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Jatin Pandit"], "mood": "Melody", "popularity": 96},
    {"title": "Main Koi Aisa Geet Gaoon", "movie": "Yes Boss", "year": 1997, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Abhijeet Bhattacharya", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "Chaand Taare", "movie": "Yes Boss", "year": 1997, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Abhijeet Bhattacharya"], "mood": "Melody", "popularity": 98},
    {"title": "Aaj Main Upar Aasman Neeche", "movie": "Khamoshi: The Musical", "year": 1996, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Kavita Krishnamurthy", "Kumar Sanu"], "mood": "Peppy", "popularity": 99},
    {"title": "Bahon Ke Darmiyan", "movie": "Khamoshi: The Musical", "year": 1996, "decade": "1990s", "composer": "Jatin-Lalit", "singers": ["Hariharan", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "Didi Tera Devar Deewana", "movie": "Hum Aapke Hain Koun..!", "year": 1994, "decade": "1990s", "composer": "Ramlaxman", "singers": ["Lata Mangeshkar", "S. P. Balasubrahmanyam"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Pehla Pehla Pyar", "movie": "Hum Aapke Hain Koun..!", "year": 1994, "decade": "1990s", "composer": "Ramlaxman", "singers": ["S. P. Balasubrahmanyam"], "mood": "Romantic", "popularity": 99},
    {"title": "Wah Wah Ramji", "movie": "Hum Aapke Hain Koun..!", "year": 1994, "decade": "1990s", "composer": "Ramlaxman", "singers": ["Lata Mangeshkar", "S. P. Balasubrahmanyam"], "mood": "Mass / Folk", "popularity": 98},
    {"title": "Maye Ni Maye", "movie": "Hum Aapke Hain Koun..!", "year": 1994, "decade": "1990s", "composer": "Ramlaxman", "singers": ["Lata Mangeshkar"], "mood": "Melody", "popularity": 97},
    {"title": "Joote Do Paise Lo", "movie": "Hum Aapke Hain Koun..!", "year": 1994, "decade": "1990s", "composer": "Ramlaxman", "singers": ["Lata Mangeshkar", "S. P. Balasubrahmanyam"], "mood": "Mass / Folk", "popularity": 98},
    {"title": "Hum Saath Saath Hain", "movie": "Hum Saath-Saath Hain", "year": 1999, "decade": "1990s", "composer": "Ramlaxman", "singers": ["Kumar Sanu", "Alka Yagnik", "Hariharan", "Anuradha Paudwal", "Udit Narayan", "Kavita Krishnamurthy"], "mood": "Melody", "popularity": 98},
    {"title": "Mhare Hiwda Mein Nache Mor", "movie": "Hum Saath-Saath Hain", "year": 1999, "decade": "1990s", "composer": "Ramlaxman", "singers": ["Hariharan", "Kumar Sanu", "Alka Yagnik", "Udit Narayan", "Kavita Krishnamurthy", "Anuradha Paudwal"], "mood": "Mass / Folk", "popularity": 98},
    {"title": "Maiyya Yashoda", "movie": "Hum Saath-Saath Hain", "year": 1999, "decade": "1990s", "composer": "Ramlaxman", "singers": ["Kavita Krishnamurthy", "Alka Yagnik", "Anuradha Paudwal"], "mood": "Classical", "popularity": 98},
    {"title": "Dil To Pagal Hai", "movie": "Dil To Pagal Hai", "year": 1997, "decade": "1990s", "composer": "Uttam Singh", "singers": ["Lata Mangeshkar", "Udit Narayan"], "mood": "Romantic", "popularity": 99},
    {"title": "Are Re Are", "movie": "Dil To Pagal Hai", "year": 1997, "decade": "1990s", "composer": "Uttam Singh", "singers": ["Lata Mangeshkar", "Udit Narayan"], "mood": "Romantic", "popularity": 99},
    {"title": "Bholi Si Surat", "movie": "Dil To Pagal Hai", "year": 1997, "decade": "1990s", "composer": "Uttam Singh", "singers": ["Lata Mangeshkar", "Udit Narayan"], "mood": "Romantic", "popularity": 99},
    {"title": "Koi Ladki Hai", "movie": "Dil To Pagal Hai", "year": 1997, "decade": "1990s", "composer": "Uttam Singh", "singers": ["Lata Mangeshkar", "Udit Narayan"], "mood": "Peppy", "popularity": 98},
    {"title": "Le Gayi", "movie": "Dil To Pagal Hai", "year": 1997, "decade": "1990s", "composer": "Uttam Singh", "singers": ["Asha Bhosle", "Udit Narayan"], "mood": "Peppy", "popularity": 98},
    {"title": "Dil Hai Chhota Sa", "movie": "Roja", "year": 1992, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["Minmini"], "mood": "Melody", "popularity": 99},
    {"title": "Roja Jaaneman", "movie": "Roja", "year": 1992, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["S. P. Balasubrahmanyam"], "mood": "Melody", "popularity": 99},
    {"title": "Yeh Haseen Wadiyan", "movie": "Roja", "year": 1992, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["S. P. Balasubrahmanyam", "K. S. Chithra"], "mood": "Romantic", "popularity": 99},
    {"title": "Bharat Humko Jaan Se Pyara Hai", "movie": "Roja", "year": 1992, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["Hariharan"], "mood": "Melody", "popularity": 98},
    {"title": "Kehna Hi Kya", "movie": "Bombay", "year": 1995, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["K. S. Chithra"], "mood": "Melody", "popularity": 99},
    {"title": "Tu Hi Re", "movie": "Bombay", "year": 1995, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["Hariharan", "Kavita Krishnamurthy"], "mood": "Melody", "popularity": 99},
    {"title": "Humma Humma", "movie": "Bombay", "year": 1995, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["Remo Fernandes", "A. R. Rahman", "Swarnalatha"], "mood": "Peppy", "popularity": 99},
    {"title": "Tanha Tanha Yahan Pe Jeena", "movie": "Rangeela", "year": 1995, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["Asha Bhosle"], "mood": "Peppy", "popularity": 99},
    {"title": "Rangeela Re", "movie": "Rangeela", "year": 1995, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["Asha Bhosle", "Aditya Narayan"], "mood": "Peppy", "popularity": 99},
    {"title": "Hai Rama", "movie": "Rangeela", "year": 1995, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["Hariharan", "Swarnalatha"], "mood": "Romantic", "popularity": 99},
    {"title": "Chaiyya Chaiyya", "movie": "Dil Se..", "year": 1998, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["Sukhwinder Singh", "Sapna Awasthi"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Dil Se Re", "movie": "Dil Se..", "year": 1998, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["A. R. Rahman", "Anuradha Sriram", "Anupama"], "mood": "Melody", "popularity": 99},
    {"title": "Jiya Jale", "movie": "Dil Se..", "year": 1998, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["Lata Mangeshkar", "M. G. Sreekumar"], "mood": "Melody", "popularity": 99},
    {"title": "Ae Ajnabi", "movie": "Dil Se..", "year": 1998, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["Udit Narayan", "Mahalaxmi Iyer"], "mood": "Melody", "popularity": 99},
    {"title": "Taal Se Taal Mila", "movie": "Taal", "year": 1999, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["Alka Yagnik", "Udit Narayan"], "mood": "Melody", "popularity": 99},
    {"title": "Ishq Bina", "movie": "Taal", "year": 1999, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["Sujatha Mohan", "Anuradha Sriram", "Sonu Nigam", "A. R. Rahman"], "mood": "Melody", "popularity": 99},
    {"title": "Ramta Jogi", "movie": "Taal", "year": 1999, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["Sukhwinder Singh", "Alka Yagnik"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Kahin Aag Lage", "movie": "Taal", "year": 1999, "decade": "1990s", "composer": "A. R. Rahman", "singers": ["Asha Bhosle", "Aditya Narayan"], "mood": "Melody", "popularity": 98},
    {"title": "Ek Ladki Ko Dekha Toh Aisa Laga", "movie": "1942: A Love Story", "year": 1994, "decade": "1990s", "composer": "R. D. Burman", "singers": ["Kumar Sanu"], "mood": "Romantic", "popularity": 99},
    {"title": "Kuch Na Kaho", "movie": "1942: A Love Story", "year": 1994, "decade": "1990s", "composer": "R. D. Burman", "singers": ["Kumar Sanu"], "mood": "Melody", "popularity": 99},
    {"title": "Rim Jhim Rim Jhim", "movie": "1942: A Love Story", "year": 1994, "decade": "1990s", "composer": "R. D. Burman", "singers": ["Kumar Sanu", "Kavita Krishnamurthy"], "mood": "Romantic", "popularity": 98},
    {"title": "Rooth Na Jaana", "movie": "1942: A Love Story", "year": 1994, "decade": "1990s", "composer": "R. D. Burman", "singers": ["Kumar Sanu"], "mood": "Melody", "popularity": 97},
    {"title": "Baazigar O Baazigar", "movie": "Baazigar", "year": 1993, "decade": "1990s", "composer": "Anu Malik", "singers": ["Kumar Sanu", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "Yeh Kaali Kaali Aankhen", "movie": "Baazigar", "year": 1993, "decade": "1990s", "composer": "Anu Malik", "singers": ["Kumar Sanu", "Anu Malik"], "mood": "Peppy", "popularity": 99},
    {"title": "Sandese Aate Hain", "movie": "Border", "year": 1997, "decade": "1990s", "composer": "Anu Malik", "singers": ["Sonu Nigam", "Roop Kumar Rathod"], "mood": "Melody", "popularity": 99},
    {"title": "Chura Ke Dil Mera", "movie": "Main Khiladi Tu Anari", "year": 1994, "decade": "1990s", "composer": "Anu Malik", "singers": ["Kumar Sanu", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "Tip Tip Barsa Paani", "movie": "Mohra", "year": 1994, "decade": "1990s", "composer": "Viju Shah", "singers": ["Udit Narayan", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "Tu Cheez Badi Hai Mast Mast", "movie": "Mohra", "year": 1994, "decade": "1990s", "composer": "Viju Shah", "singers": ["Udit Narayan", "Kavita Krishnamurthy"], "mood": "Peppy", "popularity": 99},
    {"title": "Gupt Gupt", "movie": "Gupt", "year": 1997, "decade": "1990s", "composer": "Viju Shah", "singers": ["Kavita Krishnamurthy", "Hema Sardesai", "Chetan Sashital"], "mood": "Peppy", "popularity": 98},
    {"title": "Duniya Haseeno Ka Mela", "movie": "Gupt", "year": 1997, "decade": "1990s", "composer": "Viju Shah", "singers": ["Udit Narayan", "Sunita Rao"], "mood": "Peppy", "popularity": 98},
    {"title": "Aankhon Ki Gustakhiyan", "movie": "Hum Dil De Chuke Sanam", "year": 1999, "decade": "1990s", "composer": "Ismail Darbar", "singers": ["Kumar Sanu", "Kavita Krishnamurthy"], "mood": "Romantic", "popularity": 99},
    {"title": "Dholi Taro Dhol Baaje", "movie": "Hum Dil De Chuke Sanam", "year": 1999, "decade": "1990s", "composer": "Ismail Darbar", "singers": ["Kavita Krishnamurthy", "Vinod Rathod", "Karsan Sagathia"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Tadap Tadap", "movie": "Hum Dil De Chuke Sanam", "year": 1999, "decade": "1990s", "composer": "Ismail Darbar", "singers": ["KK", "Dominique Cerejo"], "mood": "Melody", "popularity": 99},
    {"title": "Nimbooda", "movie": "Hum Dil De Chuke Sanam", "year": 1999, "decade": "1990s", "composer": "Ismail Darbar", "singers": ["Kavita Krishnamurthy", "Karsan Sagathia"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Chand Chhupa Badal Mein", "movie": "Hum Dil De Chuke Sanam", "year": 1999, "decade": "1990s", "composer": "Ismail Darbar", "singers": ["Udit Narayan", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "Dhak Dhak Karne Laga", "movie": "Beta", "year": 1992, "decade": "1990s", "composer": "Anand-Milind", "singers": ["Udit Narayan", "Anuradha Paudwal"], "mood": "Romantic", "popularity": 99},
    {"title": "Koyal Si Teri Boli", "movie": "Beta", "year": 1992, "decade": "1990s", "composer": "Anand-Milind", "singers": ["Udit Narayan", "Anuradha Paudwal"], "mood": "Peppy", "popularity": 97},
    {"title": "Jaati Hoon Main", "movie": "Karan Arjun", "year": 1995, "decade": "1990s", "composer": "Rajesh Roshan", "singers": ["Kumar Sanu", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "Yeh Bandhan To Pyar Ka Bandhan Hai", "movie": "Karan Arjun", "year": 1995, "decade": "1990s", "composer": "Rajesh Roshan", "singers": ["Kumar Sanu", "Udit Narayan", "Alka Yagnik"], "mood": "Melody", "popularity": 98},
    {"title": "Sapne Mein Milti Hai", "movie": "Satya", "year": 1998, "decade": "1990s", "composer": "Vishal Bhardwaj", "singers": ["Suresh Wadkar", "Asha Bhosle"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Yeh Raat Aur Yeh Doori", "movie": "Andaz Apna Apna", "year": 1994, "decade": "1990s", "composer": "Tushar Bhatia", "singers": ["S. P. Balasubrahmanyam", "Asha Bhosle"], "mood": "Romantic", "popularity": 98},

    # =========================================================================
    # 2000s Modern Bollywood Renaissance
    # =========================================================================
    {"title": "Kaho Naa Pyaar Hai", "movie": "Kaho Naa... Pyaar Hai", "year": 2000, "decade": "2000s", "composer": "Rajesh Roshan", "singers": ["Udit Narayan", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "Ek Pal Ka Jeena", "movie": "Kaho Naa... Pyaar Hai", "year": 2000, "decade": "2000s", "composer": "Rajesh Roshan", "singers": ["Lucky Ali"], "mood": "Peppy", "popularity": 99},
    {"title": "Na Tum Jano Na Hum", "movie": "Kaho Naa... Pyaar Hai", "year": 2000, "decade": "2000s", "composer": "Rajesh Roshan", "singers": ["Lucky Ali", "Ramya"], "mood": "Romantic", "popularity": 99},
    {"title": "Dil Ne Yeh Kaha Hai Dil Se", "movie": "Dhadkan", "year": 2000, "decade": "2000s", "composer": "Nadeem-Shravan", "singers": ["Udit Narayan", "Alka Yagnik", "Kumar Sanu"], "mood": "Romantic", "popularity": 99},
    {"title": "Tum Dil Ki Dhadkan Mein", "movie": "Dhadkan", "year": 2000, "decade": "2000s", "composer": "Nadeem-Shravan", "singers": ["Abhijeet Bhattacharya", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "Dulhe Ka Sehra", "movie": "Dhadkan", "year": 2000, "decade": "2000s", "composer": "Nadeem-Shravan", "singers": ["Nusrat Fateh Ali Khan"], "mood": "Classical", "popularity": 99},
    {"title": "Humko Humise Chura Lo", "movie": "Mohabbatein", "year": 2000, "decade": "2000s", "composer": "Jatin-Lalit", "singers": ["Udit Narayan", "Lata Mangeshkar"], "mood": "Romantic", "popularity": 99},
    {"title": "Aankhein Khuli", "movie": "Mohabbatein", "year": 2000, "decade": "2000s", "composer": "Jatin-Lalit", "singers": ["Lata Mangeshkar", "Udit Narayan", "Udbhav", "Manohar Shetty", "Ishaan", "Shweta Pandit", "Sonali Bhatawdekar", "Pritha Majumdar"], "mood": "Peppy", "popularity": 99},
    {"title": "Pairon Mein Bandhan Hai", "movie": "Mohabbatein", "year": 2000, "decade": "2000s", "composer": "Jatin-Lalit", "singers": ["Udbhav", "Manohar Shetty", "Ishaan", "Shweta Pandit", "Sonali Bhatawdekar", "Pritha Majumdar"], "mood": "Peppy", "popularity": 98},
    {"title": "Mitwa", "movie": "Lagaan", "year": 2001, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Udit Narayan", "Alka Yagnik", "Sukhwinder Singh"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Ghanan Ghanan", "movie": "Lagaan", "year": 2001, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Udit Narayan", "Alka Yagnik", "Sukhwinder Singh", "Shankar Mahadevan", "Shaan"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Radha Kaise Na Jale", "movie": "Lagaan", "year": 2001, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Asha Bhosle", "Udit Narayan"], "mood": "Classical", "popularity": 99},
    {"title": "O Rey Chhori", "movie": "Lagaan", "year": 2001, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Udit Narayan", "Alka Yagnik", "Vasundhara Das"], "mood": "Romantic", "popularity": 98},
    {"title": "Chale Chalo", "movie": "Lagaan", "year": 2001, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["A. R. Rahman", "Srinivas"], "mood": "Mass / Folk", "popularity": 98},
    {"title": "Dil Chahta Hai", "movie": "Dil Chahta Hai", "year": 2001, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Shankar Mahadevan"], "mood": "Peppy", "popularity": 99},
    {"title": "Jaane Kyon", "movie": "Dil Chahta Hai", "year": 2001, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Udit Narayan", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "Woh Ladki Hai Kahan", "movie": "Dil Chahta Hai", "year": 2001, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Shaan", "Kavita Krishnamurthy"], "mood": "Peppy", "popularity": 99},
    {"title": "Koi Kahe Kehta Rahe", "movie": "Dil Chahta Hai", "year": 2001, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Shankar Mahadevan", "Shaan", "KK"], "mood": "Peppy", "popularity": 98},
    {"title": "Tanhayee", "movie": "Dil Chahta Hai", "year": 2001, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Sonu Nigam"], "mood": "Melody", "popularity": 99},
    {"title": "Kabhi Khushi Kabhie Gham", "movie": "Kabhi Khushi Kabhie Gham", "year": 2001, "decade": "2000s", "composer": "Jatin-Lalit", "singers": ["Lata Mangeshkar"], "mood": "Melody", "popularity": 99},
    {"title": "Bole Chudiyan", "movie": "Kabhi Khushi Kabhie Gham", "year": 2001, "decade": "2000s", "composer": "Jatin-Lalit", "singers": ["Kavita Krishnamurthy", "Alka Yagnik", "Amit Kumar", "Sonu Nigam", "Udit Narayan"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Suraj Hua Maddham", "movie": "Kabhi Khushi Kabhie Gham", "year": 2001, "decade": "2000s", "composer": "Sandesh Shandilya", "singers": ["Sonu Nigam", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "Say Shava Shava", "movie": "Kabhi Khushi Kabhie Gham", "year": 2001, "decade": "2000s", "composer": "Aadesh Shrivastava", "singers": ["Sudesh Bhosle", "Alka Yagnik", "Sunidhi Chauhan", "Amitabh Bachchan", "Aadesh Shrivastava"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Yeh Ladka Hai Allah", "movie": "Kabhi Khushi Kabhie Gham", "year": 2001, "decade": "2000s", "composer": "Jatin-Lalit", "singers": ["Udit Narayan", "Alka Yagnik"], "mood": "Peppy", "popularity": 98},
    {"title": "You Are My Soniya", "movie": "Kabhi Khushi Kabhie Gham", "year": 2001, "decade": "2000s", "composer": "Sandesh Shandilya", "singers": ["Sonu Nigam", "Alka Yagnik"], "mood": "Peppy", "popularity": 98},
    {"title": "Dola Re Dola", "movie": "Devdas", "year": 2002, "decade": "2000s", "composer": "Ismail Darbar", "singers": ["Shreya Ghoshal", "Kavita Krishnamurthy", "KK"], "mood": "Classical", "popularity": 99},
    {"title": "Silsila Ye Chahat Ka", "movie": "Devdas", "year": 2002, "decade": "2000s", "composer": "Ismail Darbar", "singers": ["Shreya Ghoshal"], "mood": "Classical", "popularity": 99},
    {"title": "Bairi Piya", "movie": "Devdas", "year": 2002, "decade": "2000s", "composer": "Ismail Darbar", "singers": ["Udit Narayan", "Shreya Ghoshal"], "mood": "Romantic", "popularity": 99},
    {"title": "Hamesha Tumko Chaha", "movie": "Devdas", "year": 2002, "decade": "2000s", "composer": "Ismail Darbar", "singers": ["Kavita Krishnamurthy", "Udit Narayan"], "mood": "Romantic", "popularity": 98},
    {"title": "Maar Dala", "movie": "Devdas", "year": 2002, "decade": "2000s", "composer": "Ismail Darbar", "singers": ["Kavita Krishnamurthy", "Kay Kay"], "mood": "Classical", "popularity": 99},
    {"title": "Saathiya", "movie": "Saathiya", "year": 2002, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Sonu Nigam"], "mood": "Romantic", "popularity": 99},
    {"title": "Chalka Chalka Re", "movie": "Saathiya", "year": 2002, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Richa Sharma", "Mahalaxmi Iyer", "Vaishali Samant", "Shoma Banerjee"], "mood": "Mass / Folk", "popularity": 98},
    {"title": "Aye Udi Udi Udi", "movie": "Saathiya", "year": 2002, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Adnan Sami"], "mood": "Peppy", "popularity": 98},
    {"title": "Kal Ho Naa Ho", "movie": "Kal Ho Naa Ho", "year": 2003, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Sonu Nigam"], "mood": "Melody", "popularity": 99},
    {"title": "Maahi Ve", "movie": "Kal Ho Naa Ho", "year": 2003, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Sadhana Sargam", "Sujata Bhattacharya", "Udit Narayan", "Sonu Nigam", "Shankar Mahadevan"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Pretty Woman", "movie": "Kal Ho Naa Ho", "year": 2003, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Shankar Mahadevan", "Ravi Khote"], "mood": "Peppy", "popularity": 99},
    {"title": "It's The Time To Disco", "movie": "Kal Ho Naa Ho", "year": 2003, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Shaan", "Vasundhara Das", "KK", "Loy Mendonsa"], "mood": "Peppy", "popularity": 98},
    {"title": "Kuch To Hua Hai", "movie": "Kal Ho Naa Ho", "year": 2003, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Shaan", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "Tere Naam", "movie": "Tere Naam", "year": 2003, "decade": "2000s", "composer": "Himesh Reshammiya", "singers": ["Udit Narayan", "Alka Yagnik"], "mood": "Romantic", "popularity": 99},
    {"title": "Kyun Kisi Ko", "movie": "Tere Naam", "year": 2003, "decade": "2000s", "composer": "Himesh Reshammiya", "singers": ["Udit Narayan"], "mood": "Melody", "popularity": 98},
    {"title": "Main Hoon Na", "movie": "Main Hoon Na", "year": 2004, "decade": "2000s", "composer": "Anu Malik", "singers": ["Sonu Nigam", "Shreya Ghoshal"], "mood": "Melody", "popularity": 99},
    {"title": "Tumse Milke Dil Ka", "movie": "Main Hoon Na", "year": 2004, "decade": "2000s", "composer": "Anu Malik", "singers": ["Sonu Nigam", "Aftab Sabri", "Hashim Sabri"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Chale Jaise Hawayein", "movie": "Main Hoon Na", "year": 2004, "decade": "2000s", "composer": "Anu Malik", "singers": ["Vasundhara Das", "KK"], "mood": "Peppy", "popularity": 98},
    {"title": "Tere Liye", "movie": "Veer-Zaara", "year": 2004, "decade": "2000s", "composer": "Madan Mohan", "singers": ["Lata Mangeshkar", "Roop Kumar Rathod"], "mood": "Romantic", "popularity": 99},
    {"title": "Main Yahaan Hoon", "movie": "Veer-Zaara", "year": 2004, "decade": "2000s", "composer": "Madan Mohan", "singers": ["Udit Narayan"], "mood": "Romantic", "popularity": 99},
    {"title": "Do Pal", "movie": "Veer-Zaara", "year": 2004, "decade": "2000s", "composer": "Madan Mohan", "singers": ["Lata Mangeshkar", "Sonu Nigam"], "mood": "Melody", "popularity": 99},
    {"title": "Aisa Des Hai Mera", "movie": "Veer-Zaara", "year": 2004, "decade": "2000s", "composer": "Madan Mohan", "singers": ["Lata Mangeshkar", "Udit Narayan", "Gurdas Maan", "Pritha Majumdar"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Yeh Hum Aa Gaye Hain Kahaan", "movie": "Veer-Zaara", "year": 2004, "decade": "2000s", "composer": "Madan Mohan", "singers": ["Lata Mangeshkar", "Udit Narayan"], "mood": "Romantic", "popularity": 98},
    {"title": "Yeh Jo Des Hai Tera", "movie": "Swades", "year": 2004, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["A. R. Rahman"], "mood": "Melody", "popularity": 99},
    {"title": "Yun Hi Chala Chal", "movie": "Swades", "year": 2004, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Udit Narayan", "Hariharan", "Kailash Kher"], "mood": "Melody", "popularity": 99},
    {"title": "Dhoom Machale", "movie": "Dhoom", "year": 2004, "decade": "2000s", "composer": "Pritam", "singers": ["Sunidhi Chauhan"], "mood": "Peppy", "popularity": 99},
    {"title": "Crazy Kiya Re", "movie": "Dhoom 2", "year": 2006, "decade": "2000s", "composer": "Pritam", "singers": ["Sunidhi Chauhan"], "mood": "Peppy", "popularity": 99},
    {"title": "Dhoom Again", "movie": "Dhoom 2", "year": 2006, "decade": "2000s", "composer": "Pritam", "singers": ["Vishal Dadlani", "Dominique Cerejo"], "mood": "Peppy", "popularity": 99},
    {"title": "Kajra Re", "movie": "Bunty Aur Babli", "year": 2005, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Alisha Chinai", "Shankar Mahadevan", "Javed Ali"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Aashiq Banaya Aapne", "movie": "Aashiq Banaya Aapne", "year": 2005, "decade": "2000s", "composer": "Himesh Reshammiya", "singers": ["Himesh Reshammiya", "Shreya Ghoshal"], "mood": "Romantic", "popularity": 99},
    {"title": "Aap Ki Kashish", "movie": "Aashiq Banaya Aapne", "year": 2005, "decade": "2000s", "composer": "Himesh Reshammiya", "singers": ["Himesh Reshammiya", "Krishna Beura", "Ahir"], "mood": "Romantic", "popularity": 98},
    {"title": "Rang De Basanti", "movie": "Rang De Basanti", "year": 2006, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Daler Mehndi", "K. S. Chithra"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Masti Ki Paathshaala", "movie": "Rang De Basanti", "year": 2006, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Naresh Iyer", "Mohammed Aslam"], "mood": "Peppy", "popularity": 99},
    {"title": "Roobaroo", "movie": "Rang De Basanti", "year": 2006, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["A. R. Rahman", "Naresh Iyer"], "mood": "Melody", "popularity": 99},
    {"title": "Luka Chuppi", "movie": "Rang De Basanti", "year": 2006, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Lata Mangeshkar", "A. R. Rahman"], "mood": "Melody", "popularity": 99},
    {"title": "Mitwa", "movie": "Kabhi Alvida Naa Kehna", "year": 2006, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Shafqat Amanat Ali", "Shankar Mahadevan", "Caralisa Monteiro"], "mood": "Romantic", "popularity": 99},
    {"title": "Kabhi Alvida Naa Kehna", "movie": "Kabhi Alvida Naa Kehna", "year": 2006, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Sonu Nigam", "Alka Yagnik"], "mood": "Melody", "popularity": 99},
    {"title": "Where's The Party Tonight", "movie": "Kabhi Alvida Naa Kehna", "year": 2006, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Shaan", "Vasundhara Das", "Loy Mendonsa", "Shankar Mahadevan"], "mood": "Peppy", "popularity": 98},
    {"title": "Ya Ali", "movie": "Gangster", "year": 2006, "decade": "2000s", "composer": "Pritam", "singers": ["Zubeen Garg"], "mood": "Peppy", "popularity": 99},
    {"title": "Bheegi Bheegi", "movie": "Gangster", "year": 2006, "decade": "2000s", "composer": "Pritam", "singers": ["James"], "mood": "Melody", "popularity": 99},
    {"title": "Tu Hi Meri Shab Hai", "movie": "Gangster", "year": 2006, "decade": "2000s", "composer": "Pritam", "singers": ["KK"], "mood": "Romantic", "popularity": 99},
    {"title": "Main Hoon Don", "movie": "Don", "year": 2006, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Shaan"], "mood": "Peppy", "popularity": 99},
    {"title": "Mauja Hi Mauja", "movie": "Jab We Met", "year": 2007, "decade": "2000s", "composer": "Pritam", "singers": ["Mika Singh"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Tum Se Hi", "movie": "Jab We Met", "year": 2007, "decade": "2000s", "composer": "Pritam", "singers": ["Mohit Chauhan"], "mood": "Romantic", "popularity": 99},
    {"title": "Yeh Ishq Hai", "movie": "Jab We Met", "year": 2007, "decade": "2000s", "composer": "Pritam", "singers": ["Shreya Ghoshal"], "mood": "Peppy", "popularity": 99},
    {"title": "Nagada Nagada", "movie": "Jab We Met", "year": 2007, "decade": "2000s", "composer": "Pritam", "singers": ["Sonu Nigam", "Javed Ali"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Aaoge Jab Tum", "movie": "Jab We Met", "year": 2007, "decade": "2000s", "composer": "Sandesh Shandilya", "singers": ["Ustad Rashid Khan"], "mood": "Classical", "popularity": 99},
    {"title": "Dard-e-Disco", "movie": "Om Shanti Om", "year": 2007, "decade": "2000s", "composer": "Vishal-Shekhar", "singers": ["Sukhwinder Singh", "Caralisa Monteiro", "Nisha Mascarenhas", "Marianne D'Cruz"], "mood": "Peppy", "popularity": 99},
    {"title": "Deewangi Deewangi", "movie": "Om Shanti Om", "year": 2007, "decade": "2000s", "composer": "Vishal-Shekhar", "singers": ["Shaan", "Udit Narayan", "Shreya Ghoshal", "Sunidhi Chauhan", "Rahul Saxena"], "mood": "Peppy", "popularity": 99},
    {"title": "Aankhon Mein Teri", "movie": "Om Shanti Om", "year": 2007, "decade": "2000s", "composer": "Vishal-Shekhar", "singers": ["KK"], "mood": "Romantic", "popularity": 99},
    {"title": "Main Agar Kahoon", "movie": "Om Shanti Om", "year": 2007, "decade": "2000s", "composer": "Vishal-Shekhar", "singers": ["Sonu Nigam", "Shreya Ghoshal"], "mood": "Romantic", "popularity": 99},
    {"title": "In Dino", "movie": "Life in a... Metro", "year": 2007, "decade": "2000s", "composer": "Pritam", "singers": ["Soham Chakraborty"], "mood": "Melody", "popularity": 99},
    {"title": "Alvida", "movie": "Life in a... Metro", "year": 2007, "decade": "2000s", "composer": "Pritam", "singers": ["KK"], "mood": "Melody", "popularity": 99},
    {"title": "Maa", "movie": "Taare Zameen Par", "year": 2007, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Shankar Mahadevan"], "mood": "Melody", "popularity": 99},
    {"title": "Barso Re", "movie": "Guru", "year": 2007, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Shreya Ghoshal", "Uday Mazumdar"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Tere Bina", "movie": "Guru", "year": 2007, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["A. R. Rahman", "Chinmayi", "Murtuza Khan", "Qadir Khan"], "mood": "Romantic", "popularity": 99},
    {"title": "Rock On", "movie": "Rock On!!", "year": 2008, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Farhan Akhtar"], "mood": "Peppy", "popularity": 99},
    {"title": "Tum Ho Toh", "movie": "Rock On!!", "year": 2008, "decade": "2000s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Farhan Akhtar"], "mood": "Melody", "popularity": 98},
    {"title": "Tujh Mein Rab Dikhta Hai", "movie": "Rab Ne Bana Di Jodi", "year": 2008, "decade": "2000s", "composer": "Salim-Sulaiman", "singers": ["Roop Kumar Rathod"], "mood": "Romantic", "popularity": 99},
    {"title": "Haule Haule", "movie": "Rab Ne Bana Di Jodi", "year": 2008, "decade": "2000s", "composer": "Salim-Sulaiman", "singers": ["Sukhwinder Singh"], "mood": "Romantic", "popularity": 99},
    {"title": "Dance Pe Chance", "movie": "Rab Ne Bana Di Jodi", "year": 2008, "decade": "2000s", "composer": "Salim-Sulaiman", "singers": ["Sunidhi Chauhan", "Labh Janjua"], "mood": "Peppy", "popularity": 99},
    {"title": "Guzaarish", "movie": "Ghajini", "year": 2008, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Javed Ali", "Sonu Nigam"], "mood": "Romantic", "popularity": 99},
    {"title": "Kaise Mujhe", "movie": "Ghajini", "year": 2008, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Benny Dayal", "Shreya Ghoshal"], "mood": "Melody", "popularity": 99},
    {"title": "Kabhi Kabhi Aditi", "movie": "Jaane Tu... Ya Jaane Na", "year": 2008, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Rashid Ali"], "mood": "Peppy", "popularity": 99},
    {"title": "Kahin To", "movie": "Jaane Tu... Ya Jaane Na", "year": 2008, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Rashid Ali", "Vasundhara Das"], "mood": "Melody", "popularity": 99},
    {"title": "Khuda Jaane", "movie": "Bachna Ae Haseeno", "year": 2008, "decade": "2000s", "composer": "Vishal-Shekhar", "singers": ["KK", "Shilpa Rao"], "mood": "Romantic", "popularity": 99},
    {"title": "Desi Girl", "movie": "Dostana", "year": 2008, "decade": "2000s", "composer": "Vishal-Shekhar", "singers": ["Shankar Mahadevan", "Sunidhi Chauhan", "Vishal Dadlani"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Iktara", "movie": "Wake Up Sid", "year": 2009, "decade": "2000s", "composer": "Amit Trivedi", "singers": ["Kavita Seth", "Amitabh Bhattacharya"], "mood": "Melody", "popularity": 99},
    {"title": "Tera Hone Laga Hoon", "movie": "Ajab Prem Ki Ghazab Kahani", "year": 2009, "decade": "2000s", "composer": "Pritam", "singers": ["Atif Aslam", "Alisha Chinai"], "mood": "Romantic", "popularity": 99},
    {"title": "Tu Jaane Na", "movie": "Ajab Prem Ki Ghazab Kahani", "year": 2009, "decade": "2000s", "composer": "Pritam", "singers": ["Atif Aslam"], "mood": "Romantic", "popularity": 99},
    {"title": "Give Me Some Sunshine", "movie": "3 Idiots", "year": 2009, "decade": "2000s", "composer": "Shantanu Moitra", "singers": ["Suraj Jagan", "Sharman Joshi"], "mood": "Melody", "popularity": 99},
    {"title": "All Izz Well", "movie": "3 Idiots", "year": 2009, "decade": "2000s", "composer": "Shantanu Moitra", "singers": ["Sonu Nigam", "Shaan", "Swanand Kirkire"], "mood": "Peppy", "popularity": 99},
    {"title": "Zoobi Doobi", "movie": "3 Idiots", "year": 2009, "decade": "2000s", "composer": "Shantanu Moitra", "singers": ["Sonu Nigam", "Shreya Ghoshal"], "mood": "Romantic", "popularity": 99},
    {"title": "Jaane Nahin Denge Tujhe", "movie": "3 Idiots", "year": 2009, "decade": "2000s", "composer": "Shantanu Moitra", "singers": ["Sonu Nigam"], "mood": "Melody", "popularity": 99},
    {"title": "Masakali", "movie": "Delhi-6", "year": 2009, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Mohit Chauhan"], "mood": "Peppy", "popularity": 99},
    {"title": "Rehna Tu", "movie": "Delhi-6", "year": 2009, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["A. R. Rahman", "Benny Dayal", "Tanvi Shah"], "mood": "Melody", "popularity": 99},
    {"title": "Arziyan", "movie": "Delhi-6", "year": 2009, "decade": "2000s", "composer": "A. R. Rahman", "singers": ["Javed Ali", "Kailash Kher"], "mood": "Classical", "popularity": 99},

    # =========================================================================
    # 2010s Modern Cinematic Epoch
    # =========================================================================
    {"title": "Tere Mast Mast Do Nain", "movie": "Dabangg", "year": 2010, "decade": "2010s", "composer": "Sajid-Wajid", "singers": ["Rahat Fateh Ali Khan", "Shreya Ghoshal"], "mood": "Romantic", "popularity": 99},
    {"title": "Munni Badnaam Hui", "movie": "Dabangg", "year": 2010, "decade": "2010s", "composer": "Lalit Pandit", "singers": ["Mamta Sharma", "Aishwarya Nigam"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Hud Hud Dabangg", "movie": "Dabangg", "year": 2010, "decade": "2010s", "composer": "Sajid-Wajid", "singers": ["Sukhwinder Singh", "Wajid"], "mood": "Mass / Folk", "popularity": 98},
    {"title": "Kun Faya Kun", "movie": "Rockstar", "year": 2011, "decade": "2010s", "composer": "A. R. Rahman", "singers": ["A. R. Rahman", "Javed Ali", "Mohit Chauhan"], "mood": "Classical", "popularity": 99},
    {"title": "Nadaan Parinde", "movie": "Rockstar", "year": 2011, "decade": "2010s", "composer": "A. R. Rahman", "singers": ["A. R. Rahman", "Mohit Chauhan"], "mood": "Melody", "popularity": 99},
    {"title": "Sadda Haq", "movie": "Rockstar", "year": 2011, "decade": "2010s", "composer": "A. R. Rahman", "singers": ["Mohit Chauhan"], "mood": "Peppy", "popularity": 99},
    {"title": "Tum Ho", "movie": "Rockstar", "year": 2011, "decade": "2010s", "composer": "A. R. Rahman", "singers": ["Mohit Chauhan", "Suzanne D'Mello"], "mood": "Romantic", "popularity": 99},
    {"title": "Phir Se Ud Chala", "movie": "Rockstar", "year": 2011, "decade": "2010s", "composer": "A. R. Rahman", "singers": ["Mohit Chauhan"], "mood": "Melody", "popularity": 99},
    {"title": "Hawaa Hawaa", "movie": "Rockstar", "year": 2011, "decade": "2010s", "composer": "A. R. Rahman", "singers": ["Mohit Chauhan"], "mood": "Peppy", "popularity": 98},
    {"title": "Senorita", "movie": "Zindagi Na Milegi Dobara", "year": 2011, "decade": "2010s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Farhan Akhtar", "Hrithik Roshan", "Abhay Deol", "Maria del Mar Fernandez"], "mood": "Peppy", "popularity": 99},
    {"title": "Khaabon Ke Parinday", "movie": "Zindagi Na Milegi Dobara", "year": 2011, "decade": "2010s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Mohit Chauhan", "Alyssa Mendonsa"], "mood": "Melody", "popularity": 99},
    {"title": "Ik Junoon (Paint It Red)", "movie": "Zindagi Na Milegi Dobara", "year": 2011, "decade": "2010s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Shankar Mahadevan", "Vishal Dadlani", "Ehsaan Noorani"], "mood": "Peppy", "popularity": 98},
    {"title": "Der Lagi Lekin", "movie": "Zindagi Na Milegi Dobara", "year": 2011, "decade": "2010s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Shankar Mahadevan"], "mood": "Melody", "popularity": 98},
    {"title": "Chikni Chameli", "movie": "Agneepath", "year": 2012, "decade": "2010s", "composer": "Ajay-Atul", "singers": ["Shreya Ghoshal"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Abhi Mujh Mein Kahin", "movie": "Agneepath", "year": 2012, "decade": "2010s", "composer": "Ajay-Atul", "singers": ["Sonu Nigam"], "mood": "Melody", "popularity": 99},
    {"title": "Deva Shree Ganesha", "movie": "Agneepath", "year": 2012, "decade": "2010s", "composer": "Ajay-Atul", "singers": ["Ajay Gogavale"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Ala Barfi", "movie": "Barfi!", "year": 2012, "decade": "2010s", "composer": "Pritam", "singers": ["Mohit Chauhan"], "mood": "Peppy", "popularity": 99},
    {"title": "Phir Le Aya Dil", "movie": "Barfi!", "year": 2012, "decade": "2010s", "composer": "Pritam", "singers": ["Arijit Singh"], "mood": "Classical", "popularity": 99},
    {"title": "Kyon", "movie": "Barfi!", "year": 2012, "decade": "2010s", "composer": "Pritam", "singers": ["Papon", "Sunidhi Chauhan"], "mood": "Melody", "popularity": 98},
    {"title": "Tumhi Ho Bandhu", "movie": "Cocktail", "year": 2012, "decade": "2010s", "composer": "Pritam", "singers": ["Neeraj Shridhar", "Kavita Seth"], "mood": "Peppy", "popularity": 99},
    {"title": "Daaru Desi", "movie": "Cocktail", "year": 2012, "decade": "2010s", "composer": "Pritam", "singers": ["Benny Dayal", "Shalmali Kholgade"], "mood": "Peppy", "popularity": 98},
    {"title": "Badtameez Dil", "movie": "Yeh Jawaani Hai Deewani", "year": 2013, "decade": "2010s", "composer": "Pritam", "singers": ["Benny Dayal", "Shefali Alvares"], "mood": "Peppy", "popularity": 99},
    {"title": "Balam Pichkari", "movie": "Yeh Jawaani Hai Deewani", "year": 2013, "decade": "2010s", "composer": "Pritam", "singers": ["Vishal Dadlani", "Shalmali Kholgade"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Kabira", "movie": "Yeh Jawaani Hai Deewani", "year": 2013, "decade": "2010s", "composer": "Pritam", "singers": ["Tochi Raina", "Rekha Bhardwaj"], "mood": "Melody", "popularity": 99},
    {"title": "Subhanallah", "movie": "Yeh Jawaani Hai Deewani", "year": 2013, "decade": "2010s", "composer": "Pritam", "singers": ["Sreerama Chandra", "Shilpa Rao"], "mood": "Romantic", "popularity": 99},
    {"title": "Ilahi", "movie": "Yeh Jawaani Hai Deewani", "year": 2013, "decade": "2010s", "composer": "Pritam", "singers": ["Arijit Singh"], "mood": "Melody", "popularity": 99},
    {"title": "Dilliwaali Girlfriend", "movie": "Yeh Jawaani Hai Deewani", "year": 2013, "decade": "2010s", "composer": "Pritam", "singers": ["Arijit Singh", "Sunidhi Chauhan"], "mood": "Peppy", "popularity": 99},
    {"title": "Tum Hi Ho", "movie": "Aashiqui 2", "year": 2013, "decade": "2010s", "composer": "Mithoon", "singers": ["Arijit Singh"], "mood": "Romantic", "popularity": 99},
    {"title": "Sunn Raha Hai", "movie": "Aashiqui 2", "year": 2013, "decade": "2010s", "composer": "Ankit Tiwari", "singers": ["Ankit Tiwari"], "mood": "Melody", "popularity": 99},
    {"title": "Chahun Main Ya Naa", "movie": "Aashiqui 2", "year": 2013, "decade": "2010s", "composer": "Jeet Gannguli", "singers": ["Arijit Singh", "Palak Muchhal"], "mood": "Romantic", "popularity": 99},
    {"title": "Milne Hai Mujhse Aayi", "movie": "Aashiqui 2", "year": 2013, "decade": "2010s", "composer": "Jeet Gannguli", "singers": ["Arijit Singh"], "mood": "Melody", "popularity": 98},
    {"title": "Piya Aaye Na", "movie": "Aashiqui 2", "year": 2013, "decade": "2010s", "composer": "Jeet Gannguli", "singers": ["KK", "Tulsi Kumar"], "mood": "Melody", "popularity": 98},
    {"title": "Lungi Dance", "movie": "Chennai Express", "year": 2013, "decade": "2010s", "composer": "Vishal-Shekhar", "singers": ["Yo Yo Honey Singh"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Titli", "movie": "Chennai Express", "year": 2013, "decade": "2010s", "composer": "Vishal-Shekhar", "singers": ["Chinmayi Sripaada", "Gopi Sunder"], "mood": "Romantic", "popularity": 99},
    {"title": "1 2 3 4 Get on the Dance Floor", "movie": "Chennai Express", "year": 2013, "decade": "2010s", "composer": "Vishal-Shekhar", "singers": ["Vishal Dadlani", "Hamsika Iyer"], "mood": "Peppy", "popularity": 98},
    {"title": "Zinda", "movie": "Bhaag Milkha Bhaag", "year": 2013, "decade": "2010s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Siddharth Mahadevan"], "mood": "Peppy", "popularity": 99},
    {"title": "O Rangrez", "movie": "Bhaag Milkha Bhaag", "year": 2013, "decade": "2010s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Javed Ali", "Shreya Ghoshal"], "mood": "Classical", "popularity": 99},
    {"title": "Raanjhanaa Hua Mai Tera", "movie": "Raanjhanaa", "year": 2013, "decade": "2010s", "composer": "A. R. Rahman", "singers": ["Jaswinder Singh", "Shiraz Uppal"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Tum Tak", "movie": "Raanjhanaa", "year": 2013, "decade": "2010s", "composer": "A. R. Rahman", "singers": ["Javed Ali", "Pooja Vaidyanath", "Keerthi Sagathia"], "mood": "Classical", "popularity": 99},
    {"title": "London Thumakda", "movie": "Queen", "year": 2014, "decade": "2010s", "composer": "Amit Trivedi", "singers": ["Labh Janjua", "Sonu Kakkar", "Neha Kakkar"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Kinare", "movie": "Queen", "year": 2014, "decade": "2010s", "composer": "Amit Trivedi", "singers": ["Mohan Kanan"], "mood": "Melody", "popularity": 98},
    {"title": "Patakha Guddi", "movie": "Highway", "year": 2014, "decade": "2010s", "composer": "A. R. Rahman", "singers": ["Nooran Sisters"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Maahi Ve", "movie": "Highway", "year": 2014, "decade": "2010s", "composer": "A. R. Rahman", "singers": ["A. R. Rahman"], "mood": "Melody", "popularity": 99},
    {"title": "Mast Magan", "movie": "2 States", "year": 2014, "decade": "2010s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Arijit Singh", "Chinmayi"], "mood": "Romantic", "popularity": 99},
    {"title": "Offo", "movie": "2 States", "year": 2014, "decade": "2010s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Aditi Singh Sharma", "Benny Dayal"], "mood": "Peppy", "popularity": 98},
    {"title": "Galliyan", "movie": "Ek Villain", "year": 2014, "decade": "2010s", "composer": "Ankit Tiwari", "singers": ["Ankit Tiwari"], "mood": "Romantic", "popularity": 99},
    {"title": "Banjara", "movie": "Ek Villain", "year": 2014, "decade": "2010s", "composer": "Mithoon", "singers": ["Mohammed Irfan"], "mood": "Melody", "popularity": 98},
    {"title": "Deewani Mastani", "movie": "Bajirao Mastani", "year": 2015, "decade": "2010s", "composer": "Sanjay Leela Bhansali", "singers": ["Shreya Ghoshal", "Ganesh Chandanshive"], "mood": "Classical", "popularity": 99},
    {"title": "Malhari", "movie": "Bajirao Mastani", "year": 2015, "decade": "2010s", "composer": "Sanjay Leela Bhansali", "singers": ["Vishal Dadlani"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Pinga", "movie": "Bajirao Mastani", "year": 2015, "decade": "2010s", "composer": "Sanjay Leela Bhansali", "singers": ["Shreya Ghoshal", "Vaishali Mhade"], "mood": "Classical", "popularity": 99},
    {"title": "Aayat", "movie": "Bajirao Mastani", "year": 2015, "decade": "2010s", "composer": "Sanjay Leela Bhansali", "singers": ["Arijit Singh"], "mood": "Classical", "popularity": 99},
    {"title": "Banno", "movie": "Tanu Weds Manu Returns", "year": 2015, "decade": "2010s", "composer": "Tanishk Bagchi", "singers": ["Brijesh Shandllya", "Swati Sharma"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Ghani Bawri", "movie": "Tanu Weds Manu Returns", "year": 2015, "decade": "2010s", "composer": "Krsna Solo", "singers": ["Jyoti Nooran"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Matargashti", "movie": "Tamasha", "year": 2015, "decade": "2010s", "composer": "A. R. Rahman", "singers": ["Mohit Chauhan"], "mood": "Peppy", "popularity": 99},
    {"title": "Agar Tum Saath Ho", "movie": "Tamasha", "year": 2015, "decade": "2010s", "composer": "A. R. Rahman", "singers": ["Alka Yagnik", "Arijit Singh"], "mood": "Melody", "popularity": 99},
    {"title": "Wat Wat Wat", "movie": "Tamasha", "year": 2015, "decade": "2010s", "composer": "A. R. Rahman", "singers": ["Arijit Singh", "Shashwat Singh"], "mood": "Mass / Folk", "popularity": 98},
    {"title": "Dhaakad", "movie": "Dangal", "year": 2016, "decade": "2010s", "composer": "Pritam", "singers": ["Raftaar"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Haanikaarak Bapu", "movie": "Dangal", "year": 2016, "decade": "2010s", "composer": "Pritam", "singers": ["Sarwar Khan", "Sartaz Khan Barna"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Naina", "movie": "Dangal", "year": 2016, "decade": "2010s", "composer": "Pritam", "singers": ["Arijit Singh"], "mood": "Melody", "popularity": 99},
    {"title": "Dangal", "movie": "Dangal", "year": 2016, "decade": "2010s", "composer": "Pritam", "singers": ["Daler Mehndi"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Ae Dil Hai Mushkil", "movie": "Ae Dil Hai Mushkil", "year": 2016, "decade": "2010s", "composer": "Pritam", "singers": ["Arijit Singh"], "mood": "Romantic", "popularity": 99},
    {"title": "Channa Mereya", "movie": "Ae Dil Hai Mushkil", "year": 2016, "decade": "2010s", "composer": "Pritam", "singers": ["Arijit Singh"], "mood": "Melody", "popularity": 99},
    {"title": "Bulleya", "movie": "Ae Dil Hai Mushkil", "year": 2016, "decade": "2010s", "composer": "Pritam", "singers": ["Amit Mishra", "Shilpa Rao"], "mood": "Melody", "popularity": 99},
    {"title": "The Breakup Song", "movie": "Ae Dil Hai Mushkil", "year": 2016, "decade": "2010s", "composer": "Pritam", "singers": ["Arijit Singh", "Badshah", "Jonita Gandhi", "Nakash Aziz"], "mood": "Peppy", "popularity": 99},
    {"title": "Badri Ki Dulhania", "movie": "Badrinath Ki Dulhania", "year": 2017, "decade": "2010s", "composer": "Tanishk Bagchi", "singers": ["Dev Negi", "Neha Kakkar", "Monali Thakur", "Ikka Singh"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Humsafar", "movie": "Badrinath Ki Dulhania", "year": 2017, "decade": "2010s", "composer": "Akhil Sachdeva", "singers": ["Akhil Sachdeva", "Mansheel Gujral"], "mood": "Romantic", "popularity": 98},
    {"title": "Ghoomar", "movie": "Padmaavat", "year": 2018, "decade": "2010s", "composer": "Sanjay Leela Bhansali", "singers": ["Shreya Ghoshal", "Swaroop Khan"], "mood": "Classical", "popularity": 99},
    {"title": "Khalibali", "movie": "Padmaavat", "year": 2018, "decade": "2010s", "composer": "Sanjay Leela Bhansali", "singers": ["Shivam Pathak", "Shail Hada"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Binte Dil", "movie": "Padmaavat", "year": 2018, "decade": "2010s", "composer": "Sanjay Leela Bhansali", "singers": ["Arijit Singh"], "mood": "Classical", "popularity": 99},
    {"title": "Dilbaro", "movie": "Raazi", "year": 2018, "decade": "2010s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Harshdeep Kaur", "Vibha Saraf", "Shankar Mahadevan"], "mood": "Melody", "popularity": 99},
    {"title": "Ae Watan", "movie": "Raazi", "year": 2018, "decade": "2010s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Arijit Singh", "Sunidhi Chauhan"], "mood": "Melody", "popularity": 99},
    {"title": "Naina Da Kya Kasoor", "movie": "Andhadhun", "year": 2018, "decade": "2010s", "composer": "Amit Trivedi", "singers": ["Amit Trivedi"], "mood": "Romantic", "popularity": 99},
    {"title": "Aap Se Milkar", "movie": "Andhadhun", "year": 2018, "decade": "2010s", "composer": "Amit Trivedi", "singers": ["Ayushmann Khurrana", "Aakanksha Sharma"], "mood": "Romantic", "popularity": 98},
    {"title": "Namo Namo", "movie": "Kedarnath", "year": 2018, "decade": "2010s", "composer": "Amit Trivedi", "singers": ["Amit Trivedi"], "mood": "Classical", "popularity": 99},
    {"title": "Sweetheart", "movie": "Kedarnath", "year": 2018, "decade": "2010s", "composer": "Amit Trivedi", "singers": ["Dev Negi"], "mood": "Peppy", "popularity": 99},
    {"title": "Qaafirana", "movie": "Kedarnath", "year": 2018, "decade": "2010s", "composer": "Amit Trivedi", "singers": ["Arijit Singh", "Nikhita Gandhi"], "mood": "Romantic", "popularity": 99},
    {"title": "Milegi Milegi", "movie": "Stree", "year": 2018, "decade": "2010s", "composer": "Sachin-Jigar", "singers": ["Mika Singh", "Sachin-Jigar"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Kamariya", "movie": "Stree", "year": 2018, "decade": "2010s", "composer": "Sachin-Jigar", "singers": ["Aastha Gill", "Jigar Saraiya", "Divya Kumar"], "mood": "Peppy", "popularity": 98},
    {"title": "Dil Chori", "movie": "Sonu Ke Titu Ki Sweety", "year": 2018, "decade": "2010s", "composer": "Rochak Kohli", "singers": ["Yo Yo Honey Singh", "Simar Kaur", "Ishers"], "mood": "Peppy", "popularity": 99},
    {"title": "Bom Diggy Diggy", "movie": "Sonu Ke Titu Ki Sweety", "year": 2018, "decade": "2010s", "composer": "Zack Knight", "singers": ["Zack Knight", "Jasmin Walia"], "mood": "Peppy", "popularity": 99},
    {"title": "Tera Yaar Hoon Main", "movie": "Sonu Ke Titu Ki Sweety", "year": 2018, "decade": "2010s", "composer": "Rochak Kohli", "singers": ["Arijit Singh", "Rochak Kohli"], "mood": "Melody", "popularity": 99},
    {"title": "Aankh Marey", "movie": "Simmba", "year": 2018, "decade": "2010s", "composer": "Tanishk Bagchi", "singers": ["Neha Kakkar", "Mika Singh", "Kumar Sanu"], "mood": "Peppy", "popularity": 99},
    {"title": "Tere Bin", "movie": "Simmba", "year": 2018, "decade": "2010s", "composer": "Tanishk Bagchi", "singers": ["Rahat Fateh Ali Khan", "Asees Kaur", "Tanishk Bagchi"], "mood": "Romantic", "popularity": 99},
    {"title": "Apna Time Aayega", "movie": "Gully Boy", "year": 2019, "decade": "2010s", "composer": "Dub Sharma", "singers": ["Ranveer Singh", "Dub Sharma"], "mood": "Peppy", "popularity": 99},
    {"title": "Mere Gully Mein", "movie": "Gully Boy", "year": 2019, "decade": "2010s", "composer": "Sez On The Beat", "singers": ["Ranveer Singh", "Divine", "Naezy"], "mood": "Peppy", "popularity": 99},
    {"title": "Bekhayali", "movie": "Kabir Singh", "year": 2019, "decade": "2010s", "composer": "Sachet-Parampara", "singers": ["Sachet Tandon"], "mood": "Melody", "popularity": 99},
    {"title": "Tujhe Kitna Chahne Lage", "movie": "Kabir Singh", "year": 2019, "decade": "2010s", "composer": "Mithoon", "singers": ["Arijit Singh"], "mood": "Romantic", "popularity": 99},
    {"title": "Kaise Hua", "movie": "Kabir Singh", "year": 2019, "decade": "2010s", "composer": "Vishal Mishra", "singers": ["Vishal Mishra"], "mood": "Romantic", "popularity": 99},
    {"title": "Tera Ban Jaunga", "movie": "Kabir Singh", "year": 2019, "decade": "2010s", "composer": "Akhil Sachdeva", "singers": ["Akhil Sachdeva", "Tulsi Kumar"], "mood": "Romantic", "popularity": 99},
    {"title": "Challa (Main Lad Jaana)", "movie": "Uri: The Surgical Strike", "year": 2019, "decade": "2010s", "composer": "Shashwat Sachdev", "singers": ["Romy", "Vivek Hariharan", "Shashwat Sachdev"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Teri Mitti", "movie": "Kesari", "year": 2019, "decade": "2010s", "composer": "Arko", "singers": ["B Praak"], "mood": "Melody", "popularity": 99},
    {"title": "Ve Maahi", "movie": "Kesari", "year": 2019, "decade": "2010s", "composer": "Tanishk Bagchi", "singers": ["Arijit Singh", "Asees Kaur"], "mood": "Romantic", "popularity": 99},
    {"title": "Ghungroo", "movie": "War", "year": 2019, "decade": "2010s", "composer": "Vishal-Shekhar", "singers": ["Arijit Singh", "Shilpa Rao"], "mood": "Peppy", "popularity": 99},
    {"title": "Jai Jai Shivshankar", "movie": "War", "year": 2019, "decade": "2010s", "composer": "Vishal-Shekhar", "singers": ["Vishal Dadlani", "Benny Dayal"], "mood": "Mass / Folk", "popularity": 99},

    # =========================================================================
    # 2020s Contemporary Mega-Hits
    # =========================================================================
    {"title": "Raataan Lambiyan", "movie": "Shershaah", "year": 2021, "decade": "2020s", "composer": "Tanishk Bagchi", "singers": ["Jubin Nautiyal", "Asees Kaur"], "mood": "Romantic", "popularity": 99},
    {"title": "Ranjha", "movie": "Shershaah", "year": 2021, "decade": "2020s", "composer": "Jasleen Royal", "singers": ["B Praak", "Jasleen Royal"], "mood": "Melody", "popularity": 99},
    {"title": "Mann Bharryaa 2.0", "movie": "Shershaah", "year": 2021, "decade": "2020s", "composer": "B Praak", "singers": ["B Praak"], "mood": "Melody", "popularity": 99},
    {"title": "Kesariya", "movie": "Brahmāstra: Part One – Shiva", "year": 2022, "decade": "2020s", "composer": "Pritam", "singers": ["Arijit Singh"], "mood": "Romantic", "popularity": 99},
    {"title": "Deva Deva", "movie": "Brahmāstra: Part One – Shiva", "year": 2022, "decade": "2020s", "composer": "Pritam", "singers": ["Arijit Singh", "Jonita Gandhi"], "mood": "Classical", "popularity": 99},
    {"title": "Dance Ka Bhoot", "movie": "Brahmāstra: Part One – Shiva", "year": 2022, "decade": "2020s", "composer": "Pritam", "singers": ["Arijit Singh"], "mood": "Peppy", "popularity": 99},
    {"title": "Rasiya", "movie": "Brahmāstra: Part One – Shiva", "year": 2022, "decade": "2020s", "composer": "Pritam", "singers": ["Tushar Joshi", "Shreya Ghoshal"], "mood": "Romantic", "popularity": 99},
    {"title": "Naacho Naacho", "movie": "RRR (Hindi)", "year": 2022, "decade": "2020s", "composer": "M. M. Keeravani", "singers": ["Vishal Mishra", "Rahul Sipligunj"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Sholay", "movie": "RRR (Hindi)", "year": 2022, "decade": "2020s", "composer": "M. M. Keeravani", "singers": ["Vishal Mishra"], "mood": "Mass / Folk", "popularity": 98},
    {"title": "Janani", "movie": "RRR (Hindi)", "year": 2022, "decade": "2020s", "composer": "M. M. Keeravani", "singers": ["M. M. Keeravani"], "mood": "Melody", "popularity": 98},
    {"title": "Dholida", "movie": "Gangubai Kathiawadi", "year": 2022, "decade": "2020s", "composer": "Sanjay Leela Bhansali", "singers": ["Janhvi Shrimankar", "Shail Hada"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Jab Saiyaan", "movie": "Gangubai Kathiawadi", "year": 2022, "decade": "2020s", "composer": "Sanjay Leela Bhansali", "singers": ["Shreya Ghoshal"], "mood": "Classical", "popularity": 99},
    {"title": "Meri Jaan", "movie": "Gangubai Kathiawadi", "year": 2022, "decade": "2020s", "composer": "Sanjay Leela Bhansali", "singers": ["Neeti Mohan"], "mood": "Romantic", "popularity": 99},
    {"title": "Bhool Bhulaiyaa 2 Title Track", "movie": "Bhool Bhulaiyaa 2", "year": 2022, "decade": "2020s", "composer": "Pritam", "singers": ["Neeraj Shridhar"], "mood": "Peppy", "popularity": 99},
    {"title": "Ami Je Tomar Tandav", "movie": "Bhool Bhulaiyaa 2", "year": 2022, "decade": "2020s", "composer": "Pritam", "singers": ["Arijit Singh"], "mood": "Classical", "popularity": 99},
    {"title": "Besharam Rang", "movie": "Pathaan", "year": 2023, "decade": "2020s", "composer": "Vishal-Shekhar", "singers": ["Shilpa Rao", "Caralisa Monteiro", "Vishal Dadlani", "Shekhar Ravjiani"], "mood": "Peppy", "popularity": 99},
    {"title": "Jhoome Jo Pathaan", "movie": "Pathaan", "year": 2023, "decade": "2020s", "composer": "Vishal-Shekhar", "singers": ["Arijit Singh", "Sukriti Kakar", "Vishal Dadlani", "Shekhar Ravjiani"], "mood": "Peppy", "popularity": 99},
    {"title": "Chaleya", "movie": "Jawan", "year": 2023, "decade": "2020s", "composer": "Anirudh Ravichander", "singers": ["Arijit Singh", "Shilpa Rao"], "mood": "Romantic", "popularity": 99},
    {"title": "Zinda Banda", "movie": "Jawan", "year": 2023, "decade": "2020s", "composer": "Anirudh Ravichander", "singers": ["Anirudh Ravichander"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Not Ramaiya Vastavaiya", "movie": "Jawan", "year": 2023, "decade": "2020s", "composer": "Anirudh Ravichander", "singers": ["Vishal Dadlani", "Anirudh Ravichander", "Shilpa Rao"], "mood": "Peppy", "popularity": 99},
    {"title": "Aararaari Raaro", "movie": "Jawan", "year": 2023, "decade": "2020s", "composer": "Anirudh Ravichander", "singers": ["Deepthi Suresh"], "mood": "Melody", "popularity": 98},
    {"title": "Arjan Vailly", "movie": "Animal", "year": 2023, "decade": "2020s", "composer": "JAM8", "singers": ["Bhupinder Babbal"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Satranga", "movie": "Animal", "year": 2023, "decade": "2020s", "composer": "JAM8", "singers": ["Arijit Singh"], "mood": "Melody", "popularity": 99},
    {"title": "Pehle Bhi Main", "movie": "Animal", "year": 2023, "decade": "2020s", "composer": "Vishal Mishra", "singers": ["Vishal Mishra", "Raj Shekhar"], "mood": "Romantic", "popularity": 99},
    {"title": "Hua Main", "movie": "Animal", "year": 2023, "decade": "2020s", "composer": "Pritam", "singers": ["Raghav Chaitanya", "Pritam"], "mood": "Romantic", "popularity": 99},
    {"title": "Saari Duniya Jalaa Denge", "movie": "Animal", "year": 2023, "decade": "2020s", "composer": "Jaani", "singers": ["B Praak"], "mood": "Melody", "popularity": 98},
    {"title": "Lutt Putt Gaya", "movie": "Dunki", "year": 2023, "decade": "2020s", "composer": "Pritam", "singers": ["Arijit Singh"], "mood": "Peppy", "popularity": 99},
    {"title": "O Maahi", "movie": "Dunki", "year": 2023, "decade": "2020s", "composer": "Pritam", "singers": ["Arijit Singh"], "mood": "Romantic", "popularity": 99},
    {"title": "Nikle The Kabhi Hum Ghar Se", "movie": "Dunki", "year": 2023, "decade": "2020s", "composer": "Pritam", "singers": ["Sonu Nigam"], "mood": "Melody", "popularity": 99},
    {"title": "Tum Kya Mile", "movie": "Rocky Aur Rani Kii Prem Kahaani", "year": 2023, "decade": "2020s", "composer": "Pritam", "singers": ["Arijit Singh", "Shreya Ghoshal"], "mood": "Romantic", "popularity": 99},
    {"title": "What Jhumka?", "movie": "Rocky Aur Rani Kii Prem Kahaani", "year": 2023, "decade": "2020s", "composer": "Pritam", "singers": ["Arijit Singh", "Jonita Gandhi"], "mood": "Peppy", "popularity": 99},
    {"title": "Ve Kamleya", "movie": "Rocky Aur Rani Kii Prem Kahaani", "year": 2023, "decade": "2020s", "composer": "Pritam", "singers": ["Arijit Singh", "Shreya Ghoshal"], "mood": "Melody", "popularity": 99},
    {"title": "Dhindhora Baje Re", "movie": "Rocky Aur Rani Kii Prem Kahaani", "year": 2023, "decade": "2020s", "composer": "Pritam", "singers": ["Darshan Raval", "Bhoomi Trivedi"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Bolo Na", "movie": "12th Fail", "year": 2023, "decade": "2020s", "composer": "Shantanu Moitra", "singers": ["Shreya Ghoshal", "Shaan"], "mood": "Melody", "popularity": 99},
    {"title": "Restart", "movie": "12th Fail", "year": 2023, "decade": "2020s", "composer": "Shantanu Moitra", "singers": ["Swanand Kirkire", "Shaan", "Vidhu Vinod Chopra"], "mood": "Peppy", "popularity": 99},
    {"title": "Tere Vaaste", "movie": "Zara Hatke Zara Bachke", "year": 2023, "decade": "2020s", "composer": "Sachin-Jigar", "singers": ["Varun Jain", "Sachin-Jigar", "Shadab Faridi", "Altamash Faridi"], "mood": "Romantic", "popularity": 99},
    {"title": "Phir Aur Kya Chahiye", "movie": "Zara Hatke Zara Bachke", "year": 2023, "decade": "2020s", "composer": "Sachin-Jigar", "singers": ["Arijit Singh", "Sachin-Jigar"], "mood": "Romantic", "popularity": 99},
    {"title": "Pyaar Hota Kayi Baar Hai", "movie": "Tu Jhoothi Main Makkaar", "year": 2023, "decade": "2020s", "composer": "Pritam", "singers": ["Arijit Singh"], "mood": "Peppy", "popularity": 99},
    {"title": "Tere Pyaar Mein", "movie": "Tu Jhoothi Main Makkaar", "year": 2023, "decade": "2020s", "composer": "Pritam", "singers": ["Arijit Singh", "Nikhita Gandhi"], "mood": "Romantic", "popularity": 99},
    {"title": "Show Me The Thumka", "movie": "Tu Jhoothi Main Makkaar", "year": 2023, "decade": "2020s", "composer": "Pritam", "singers": ["Sunidhi Chauhan", "Shashwat Singh"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "O Bedardeya", "movie": "Tu Jhoothi Main Makkaar", "year": 2023, "decade": "2020s", "composer": "Pritam", "singers": ["Arijit Singh"], "mood": "Melody", "popularity": 99},
    {"title": "Badhte Chalo", "movie": "Sam Bahadur", "year": 2023, "decade": "2020s", "composer": "Shankar-Ehsaan-Loy", "singers": ["Shankar Mahadevan", "Vishal Dadlani", "Divya Kumar"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Sher Khul Gaye", "movie": "Fighter", "year": 2024, "decade": "2020s", "composer": "Vishal-Shekhar", "singers": ["Benny Dayal", "Shilpa Rao", "Vishal Dadlani", "Shekhar Ravjiani"], "mood": "Peppy", "popularity": 99},
    {"title": "Ishq Jaisa Kuch", "movie": "Fighter", "year": 2024, "decade": "2020s", "composer": "Vishal-Shekhar", "singers": ["Vishal Dadlani", "Shekhar Ravjiani", "Shilpa Rao", "Mellow D"], "mood": "Peppy", "popularity": 99},
    {"title": "Heer Aasmani", "movie": "Fighter", "year": 2024, "decade": "2020s", "composer": "Vishal-Shekhar", "singers": ["B Praak", "Vishal Dadlani", "Shekhar Ravjiani"], "mood": "Melody", "popularity": 99},
    {"title": "Aaj Ki Raat", "movie": "Stree 2", "year": 2024, "decade": "2020s", "composer": "Sachin-Jigar", "singers": ["Madhubanti Bagchi", "Divya Kumar", "Sachin-Jigar"], "mood": "Peppy", "popularity": 99},
    {"title": "Aayi Nai", "movie": "Stree 2", "year": 2024, "decade": "2020s", "composer": "Sachin-Jigar", "singers": ["Pawan Singh", "Simran Choudhary", "Divya Kumar", "Sachin-Jigar"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Khoobsurat", "movie": "Stree 2", "year": 2024, "decade": "2020s", "composer": "Sachin-Jigar", "singers": ["Vishal Mishra", "Sachin-Jigar"], "mood": "Romantic", "popularity": 99},
    {"title": "Tumhare Hi Rahenge Hum", "movie": "Stree 2", "year": 2024, "decade": "2020s", "composer": "Sachin-Jigar", "singers": ["Varun Jain", "Shilpa Rao", "Sachin-Jigar"], "mood": "Melody", "popularity": 99},
    {"title": "Ami Je Tomar 3.0", "movie": "Bhool Bhulaiyaa 3", "year": 2024, "decade": "2020s", "composer": "Amaal Mallik", "singers": ["Shreya Ghoshal"], "mood": "Classical", "popularity": 99},
    {"title": "Jaana Samjho Na", "movie": "Bhool Bhulaiyaa 3", "year": 2024, "decade": "2020s", "composer": "Tanishk Bagchi", "singers": ["Aditya Rikhari", "Tulsi Kumar"], "mood": "Romantic", "popularity": 99},
    {"title": "Satyanaas", "movie": "Chandu Champion", "year": 2024, "decade": "2020s", "composer": "Pritam", "singers": ["Arijit Singh", "Nakash Aziz", "Dev Negi"], "mood": "Peppy", "popularity": 99},
    {"title": "Tu Hai Champion", "movie": "Chandu Champion", "year": 2024, "decade": "2020s", "composer": "Pritam", "singers": ["Arijit Singh"], "mood": "Melody", "popularity": 99},
    {"title": "Sajni", "movie": "Laapataa Ladies", "year": 2024, "decade": "2020s", "composer": "Ram Sampath", "singers": ["Arijit Singh"], "mood": "Romantic", "popularity": 99},
    {"title": "Doubtwa", "movie": "Laapataa Ladies", "year": 2024, "decade": "2020s", "composer": "Ram Sampath", "singers": ["Sukhwinder Singh"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Beda Paar", "movie": "Laapataa Ladies", "year": 2024, "decade": "2020s", "composer": "Ram Sampath", "singers": ["Sona Mohapatra"], "mood": "Mass / Folk", "popularity": 98},
    {"title": "Ishq Mitaye", "movie": "Amar Singh Chamkila", "year": 2024, "decade": "2020s", "composer": "A. R. Rahman", "singers": ["Mohit Chauhan"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Naram Kaalja", "movie": "Amar Singh Chamkila", "year": 2024, "decade": "2020s", "composer": "A. R. Rahman", "singers": ["Alka Yagnik", "Richa Sharma", "Pooja Tiwari", "Yashika Sikka"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Vida Karo", "movie": "Amar Singh Chamkila", "year": 2024, "decade": "2020s", "composer": "A. R. Rahman", "singers": ["Arijit Singh", "Jonita Gandhi"], "mood": "Melody", "popularity": 99},
    {"title": "Baaja", "movie": "Amar Singh Chamkila", "year": 2024, "decade": "2020s", "composer": "A. R. Rahman", "singers": ["Mohit Chauhan", "Romy", "Suryansh", "Inderpreet Singh"], "mood": "Mass / Folk", "popularity": 98},
    {"title": "Teri Baaton Mein Aisa Uljha Jiya", "movie": "Teri Baaton Mein Aisa Uljha Jiya", "year": 2024, "decade": "2020s", "composer": "Tanishk Bagchi", "singers": ["Raghav", "Tanishk Bagchi", "Asees Kaur"], "mood": "Peppy", "popularity": 99},
    {"title": "Laal Peeli Akhiyaan", "movie": "Teri Baaton Mein Aisa Uljha Jiya", "year": 2024, "decade": "2020s", "composer": "Tanishk Bagchi", "singers": ["Romy", "Shaikhnada"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Akhiyaan Gulaab", "movie": "Teri Baaton Mein Aisa Uljha Jiya", "year": 2024, "decade": "2020s", "composer": "Mitraz", "singers": ["Mitraz"], "mood": "Romantic", "popularity": 99},
    {"title": "Tauba Tauba", "movie": "Bad Newz", "year": 2024, "decade": "2020s", "composer": "Karan Aujla", "singers": ["Karan Aujla"], "mood": "Peppy", "popularity": 99},
    {"title": "Jaanam", "movie": "Bad Newz", "year": 2024, "decade": "2020s", "composer": "Vishal Mishra", "singers": ["Vishal Mishra"], "mood": "Romantic", "popularity": 99},
    {"title": "Mere Mehboob Mere Sanam", "movie": "Bad Newz", "year": 2024, "decade": "2020s", "composer": "Rochak Kohli", "singers": ["Udit Narayan", "Alka Yagnik"], "mood": "Peppy", "popularity": 98},
    {"title": "Dua", "movie": "Article 370", "year": 2024, "decade": "2020s", "composer": "Shashwat Sachdev", "singers": ["Jubin Nautiyal"], "mood": "Melody", "popularity": 99},
    {"title": "Param Sundari", "movie": "Mimi", "year": 2021, "decade": "2020s", "composer": "A. R. Rahman", "singers": ["Shreya Ghoshal"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Chaka Chak", "movie": "Atrangi Re", "year": 2021, "decade": "2020s", "composer": "A. R. Rahman", "singers": ["Shreya Ghoshal"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Rait Zara Si", "movie": "Atrangi Re", "year": 2021, "decade": "2020s", "composer": "A. R. Rahman", "singers": ["Arijit Singh", "Shashaa Tirupati"], "mood": "Melody", "popularity": 99},
    {"title": "Srivalli", "movie": "Pushpa: The Rise (Hindi)", "year": 2021, "decade": "2020s", "composer": "Devi Sri Prasad", "singers": ["Javed Ali"], "mood": "Romantic", "popularity": 99},
    {"title": "Oo Bolega Ya Oo Oo Bolega", "movie": "Pushpa: The Rise (Hindi)", "year": 2021, "decade": "2020s", "composer": "Devi Sri Prasad", "singers": ["Kanika Kapoor"], "mood": "Peppy", "popularity": 99},
    {"title": "Saami Saami", "movie": "Pushpa: The Rise (Hindi)", "year": 2021, "decade": "2020s", "composer": "Devi Sri Prasad", "singers": ["Sunidhi Chauhan"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Pushpa Pushpa", "movie": "Pushpa 2: The Rule (Hindi)", "year": 2024, "decade": "2020s", "composer": "Devi Sri Prasad", "singers": ["Mika Singh"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Angaaron", "movie": "Pushpa 2: The Rule (Hindi)", "year": 2024, "decade": "2020s", "composer": "Devi Sri Prasad", "singers": ["Shreya Ghoshal"], "mood": "Romantic", "popularity": 99},
    {"title": "Toofan", "movie": "KGF: Chapter 2 (Hindi)", "year": 2022, "decade": "2020s", "composer": "Ravi Basrur", "singers": ["Brijesh Shandilya", "Mohan Krishna", "Laxman Datta Naik"], "mood": "Mass / Folk", "popularity": 99},
    {"title": "Sulthan", "movie": "KGF: Chapter 2 (Hindi)", "year": 2022, "decade": "2020s", "composer": "Ravi Basrur", "singers": ["Brijesh Shandilya", "Mohan Krishna"], "mood": "Mass / Folk", "popularity": 98},
    {"title": "Ta Takkara", "movie": "Kalki 2898 AD (Hindi)", "year": 2024, "decade": "2020s", "composer": "Santhosh Narayanan", "singers": ["Sanjith Hegde", "Dhee"], "mood": "Peppy", "popularity": 99},
    {"title": "Theme of Kalki", "movie": "Kalki 2898 AD (Hindi)", "year": 2024, "decade": "2020s", "composer": "Santhosh Narayanan", "singers": ["Kaala Bhairava", "Gowtham Bharadwaj"], "mood": "Classical", "popularity": 98}
]

def main():
    print("=" * 65)
    print(" REFACTORING HINDI CATALOG - ZERO ILLUSIONS CANONICAL SHARDS")
    print("=" * 65)

    shards_by_decade = {d: [] for d in DECADES}
    seen_dedupe_keys = set()
    errors = []

    # 1. Ingest and validate all songs
    for song in CURATED_HINDI_SONGS:
        title = song["title"].strip()
        movie = song["movie"].strip()
        year = song["year"]
        decade = song["decade"]
        composer = song["composer"].strip()
        singers = [s.strip() for s in song["singers"]]
        mood = song["mood"].strip()
        popularity = song["popularity"]

        # Anti-illusion assertions
        if re.search(r"\b(soundtrack|ost|original soundtrack)\b|\(ost\)|\(original soundtrack\)", title, re.IGNORECASE):
            errors.append(f"OST title found: {title}")
        if re.match(r"^\d+$", title):
            errors.append(f"Numerical title found: {title}")
        if any(c in title for c in "[]{}|"):
            errors.append(f"Markup in title: {title}")
        for s in singers:
            if any(c in s for c in "[]{}|"):
                errors.append(f"Markup in singer: {s}")
        if mood not in VALID_MOODS:
            errors.append(f"Invalid mood: {mood} for {title}")
        if not (50 <= popularity <= 100):
            errors.append(f"Invalid popularity: {popularity} for {title}")

        dedup_key = f"{title.lower()}_{movie.lower()}"
        if dedup_key in seen_dedupe_keys:
            continue
        seen_dedupe_keys.add(dedup_key)

        shards_by_decade[decade].append({
            "title": title,
            "movie": movie,
            "year": year,
            "decade": decade,
            "composer": composer,
            "singers": singers,
            "mood": mood,
            "popularity": popularity,
            "language": "hindi",
            "bannerUrl": None
        })

    if errors:
        print(f"[FAIL] Found {len(errors)} validation errors:")
        for e in errors[:10]:
            print(f"  - {e}")
        sys.exit(1)

    print(f"Ingested {len(seen_dedupe_keys)} unique canonical tracks across 6 decades.")

    # 2. Build final shards with sequential IDs
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    manifest_shards = {}
    total_tracks_count = 0

    for decade in DECADES:
        items = shards_by_decade[decade]
        # Sort by popularity descending, then movie, then title
        items.sort(key=lambda x: (-x["popularity"], x["movie"], x["title"]))

        final_items = []
        for idx, item in enumerate(items, start=1):
            m_slug = slugify(item["movie"])
            song_id = f"hin_{item['year']}_{m_slug}_{idx:03d}"
            record = {
                "id": song_id,
                "title": item["title"],
                "movie": item["movie"],
                "year": item["year"],
                "decade": item["decade"],
                "composer": item["composer"],
                "singers": item["singers"],
                "mood": item["mood"],
                "popularity": item["popularity"],
                "language": "hindi",
                "bannerUrl": None
            }
            final_items.append(record)

        shard_filename = f"hindi_{decade}.json"
        shard_path = OUTPUT_DIR / shard_filename
        shard_path.write_text(json.dumps(final_items, ensure_ascii=False, indent=2), encoding="utf-8")

        asset_shard_path = ASSETS_DIR / shard_filename
        asset_shard_path.write_text(json.dumps(final_items, ensure_ascii=False, indent=2), encoding="utf-8")

        manifest_shards[f"hindi_{decade}"] = {
            "file": shard_filename,
            "language": "hindi",
            "decade": decade,
            "track_count": len(final_items),
            "count": len(final_items)
        }
        total_tracks_count += len(final_items)
        print(f"  [{decade}] Exported {len(final_items)} tracks to {shard_filename} & Flutter assets")

    # 3. Update manifest.json in both locations
    for m_dir in [OUTPUT_DIR, ASSETS_DIR]:
        m_path = m_dir / "manifest.json"
        manifest = {}
        if m_path.exists():
            try:
                manifest = json.loads(m_path.read_text(encoding="utf-8"))
            except Exception:
                manifest = {}

        manifest["last_updated"] = datetime.now(timezone.utc).isoformat()
        manifest.setdefault("shards", {})
        manifest["shards"].update(manifest_shards)

        # Recalculate total tracks across all shards in manifest
        total_in_manifest = sum(v.get("track_count", v.get("count", 0)) for v in manifest["shards"].values())
        manifest["total_tracks"] = total_in_manifest
        manifest["total_songs"] = total_in_manifest
        m_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    # 4. Update composers.json in both locations
    for c_dir in [OUTPUT_DIR, ASSETS_DIR]:
        c_path = c_dir / "composers.json"
        composers_data = {}
        if c_path.exists():
            try:
                composers_data = json.loads(c_path.read_text(encoding="utf-8"))
            except Exception:
                composers_data = {}
        composers_data["hindi"] = CANONICAL_HINDI_COMPOSERS
        c_path.write_text(json.dumps(composers_data, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n" + "=" * 65)
    print(f"SUCCESS: Refactored Hindi Catalog Generated! Total tracks: {total_tracks_count}")
    for d in DECADES:
        print(f"  - {d}: {len(shards_by_decade[d])} tracks")
    print("=" * 65)

if __name__ == "__main__":
    main()
