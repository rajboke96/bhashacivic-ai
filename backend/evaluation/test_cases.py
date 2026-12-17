KEYWORD_RULES = {
    "Hydraulic": ["water", "pipe", "pipeline", "tap", "leak", "paani", "pani"],
    "Roads": ["road", "pothole", "traffic", "signal", "footpath", "sadak", "rasta"],
    "SWM": ["garbage", "trash", "toilet", "sewage", "kachra", "swm", "clean"],
    "Electric": ["light", "streetlight", "electric", "wire", "pole", "bijli", "dark"],
    "Storm Water Drain": ["drain", "rain", "flood", "waterlogging", "nallah", "nala", "gutter"],
}

DUPLICATE_TEST_PAIRS = [
    ("Drinking water pipe burst near Dadar station, clean water flowing on street", "दादर स्टेशन जवळ पिण्याच्या पाण्याचा पाईप फुटला आहे, रस्त्यावर पाणी वाहत आहे", True),
    ("Streetlight pole number 14 is not working since last three nights, total darkness", "पिछले तीन रातों से स्ट्रीट लाइट बंद है, पूरी सड़क पर अंधेरा है", True),
    ("Overflowing garbage bin outside market gate, bad smell and stray dogs", "मार्केट गेट के बाहर कचरा कुंडी भरी हुई है, बहुत बदबू आ रही है", True),
    ("Clogged storm water drain causing rainwater flooding in underpass", "बरसाती नाला जाम होने से अंडरपास में बारिश का पानी भर गया है", True),
    ("Drinking water pipe burst near Dadar station", "Traffic signal not working near Dadar station", False),
    ("Streetlight not working on Linking Road", "Overflowing garbage bin on Linking Road", False),
    ("Deep pothole on main highway causing traffic jam", "No drinking water supply in apartment taps today", False),
    ("Live electric wire hanging dangerously near school gate", "Blocked rainwater drain overflowing near school gate", False),
]

RETRIEVAL_CORPUS = [
    "Main drinking water pipeline burst and flooded the footpath",
    "Traffic signal broken at main highway junction causing heavy jam",
    "Garbage dump overflowing with foul smell and mosquitoes",
    "High voltage electric wire snapped and hanging on road",
    "Monsoon rainwater clogged inside storm water nallah",
]

RETRIEVAL_QUERIES = [
    ("पाण्याचा मुख्य पाईप फुटला आहे", "Marathi", 0),
    ("चौराहे पर ट्रैफिक सिग्नल खराब है", "Hindi", 1),
    ("कचरे का ढेर लगा है और बदबू आ रही है", "Hindi", 2),
    ("बिजली का तार टूट कर सड़क पर लटक रहा है", "Hindi", 3),
    ("बरसाती नाला जाम हो गया है", "Hindi", 4),
]
