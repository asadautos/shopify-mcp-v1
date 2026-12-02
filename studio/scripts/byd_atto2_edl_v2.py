"""BYD Atto 2 reel, v2 edit list (after client feedback).

Changes from v1: no spoken words are dropped (cuts come only from measured silences), mud flap and QuikSlide lines
restored, far more B-roll (floor mats wide + close + centre, glass protector being applied, showroom, accessories).

All times are seconds in the RAW main clip IMG_7580.MOV.
"""
MAIN = "IMG_7580.MOV"

HOOK = (24.23, 28.14)            # moved to the front, headline only (rule 6)
HOOK_HEADLINE = r"Naye {\1c&H30D5C6&}Atto 2{\1c&HFFFFFF&} pe\Nyeh kya ho gaya?"
BODY = [(2.10, 23.79), (28.64, 109.10)]   # everything after the salaam, minus the hook stretch
SILENCES_FILE = "transcripts/silences_7580.txt"
KEEP_AIR = 0.07                  # seconds of air kept each side of a removed pause

# (raw_from, raw_to, source, source_in): picture replaced, your voice keeps playing
BROLL = [
    (3.92, 5.40, "IMG_7552.MOV", 0.4),     # store / car at Model Town
    # 16.10-17.92 stays on you next to the mud flaps
    (17.92, 19.94, "IMG_7553.MOV", 0.1),   # "Asad Autos pe" - real showroom sign with the Atto 2
    (30.90, 32.75, "MAIN", 9.70),          # covers the moment the kameez blocks the lens
    (36.62, 38.58, "IMG_7504.MOV", 0.3),   # trunk wide, mat in
    (38.58, 40.14, "IMG_7499.MOV", 2.6),   # "FOR ATTO 2" embossed
    (40.14, 42.02, "IMG_7501.MOV", 2.4),   # full trunk mat, centre
    (42.02, 43.10, "IMG_7512.MOV", 1.8),
    (44.60, 46.72, "IMG_7503.MOV", 1.6),
    (48.76, 50.74, "IMG_7500.MOV", 1.4),
    (52.02, 54.24, "IMG_7502.MOV", 1.4),
    (54.24, 55.62, "IMG_7495.MOV", 0.9),   # "TPE floor mats" - whole passenger mat, logo
    (56.60, 58.58, "IMG_7492.MOV", 1.0),   # driver footwell wide, full mat
    (58.58, 59.76, "IMG_7487.MOV", 0.9),   # "back wala" - rear mat full
    (59.76, 61.90, "IMG_7505.MOV", 0.6),   # wide through the open door
    (61.90, 63.00, "IMG_7506.MOV", 0.8),   # "passenger side" - whole mat
    (63.00, 64.18, "IMG_7508.MOV", 0.7),
    (64.18, 65.60, "IMG_7493.MOV", 1.0),   # driver mat centre, red logo
    (65.60, 67.08, "IMG_7494.MOV", 5.2),   # "accurate" - close on mat edge + logo
    (67.08, 68.74, "IMG_7565.MOV", 2.4),   # infotainment screen
    (68.74, 69.96, "IMG_7549.MOV", 0.3),   # screen cleaned with cloth
    (69.96, 71.34, "IMG_7574.MOV", 1.2),   # instrument cluster
    (71.34, 72.54, "IMG_7555.MOV", 8.8),   # glass protector being applied to the screen
    (72.54, 73.70, "IMG_7558.MOV", 5.6),   # ...and to the cluster
    (73.70, 74.70, "IMG_7563.MOV", 0.8),   # touch test
    (74.70, 75.64, "IMG_7579.MOV", 1.4),   # cluster after
    (75.64, 77.90, "IMG_7497.MOV", 0.9),   # driving side fitting, wide
    (78.25, 79.68, "IMG_7496.MOV", 3.9),   # "kis qadar amazing" - close, pedal + logo
    (81.24, 83.18, "IMG_7554.MOV", 0.4),   # "Asad Autos ki Model Town"
    (88.50, 89.76, "IMG_7543.MOV", 0.3),   # "BYD Atto 2 ki"
    (89.76, 91.06, "IMG_7536.MOV", 0.4),   # "koi bhi accessory" - trays on bonnet
    (95.06, 96.75, "IMG_7528.MOV", 1.8),   # "interior kit" - console organiser
    (97.18, 98.10, "IMG_7570.MOV", 1.4),   # key cover
    (98.18, 99.50, "IMG_7537.MOV", 25.0),  # "bohat saari accessories"
]

# slow push-ins on your face (main clip only), max 4%
ZOOMS = [(2.10, 3.92, 0.04), (22.04, 23.79, 0.03), (79.68, 81.24, 0.03), (99.50, 104.30, 0.04)]

# Roman Urdu captions: (raw_start, raw_end, text). *word* = lime keyword
CAPTIONS = [
    (2.10, 3.92, "Is waqt *BYD* *Atto* *2*"), (3.92, 5.40, "hamare Model Town wale"), (5.40, 6.64, "store pe aaya hua hai."),
    (6.64, 7.48, "Is ke andar hum ne"), (7.48, 8.50, "kuch cheezein install ki hain,"), (8.50, 9.72, "jaise ke yeh ek"),
    (9.72, 10.84, "*mud* *flaps* hai"), (10.84, 12.42, "for BYD Atto 2."), (12.42, 14.12, "Yeh bilkul *precisely*"),
    (14.12, 16.10, "designed fitting."), (16.10, 17.92, "Yeh proper aap ko milenge"),
    (17.92, 19.94, "*Asad* *Autos* pe, BYD Atto 2 ke."), (19.94, 20.84, "Yeh back wala"), (20.84, 22.04, "aur yeh front wala."),
    (22.04, 23.60, "Is ka bohat zyada *faida* hota hai."),
    (28.64, 29.58, "Yeh lagwane ke baad"), (29.58, 30.70, "*keechar* se bach jaati hai"), (30.70, 31.52, "aap ki gaari,"),
    (31.52, 32.80, "mud waghera nahi urta."),
    (33.62, 34.94, "Is ke baad hum chalte hain"), (34.94, 36.62, "jaldi se *trunk* ki taraf."),
    (36.62, 38.58, "Is ke andar hum ne yeh"), (38.58, 40.14, "ek *TPE* material ka"), (40.14, 42.02, "Atto 2 ka,"),
    (42.02, 43.10, "is pe mention hai,"), (43.10, 44.60, "trunk mat bhi daala hai."), (44.60, 45.52, "Is ka bara faida hai,"),
    (45.52, 46.72, "koi bhi liquid wali cheez,"), (46.72, 48.76, "koi gandi, koi mitti wali cheez,"),
    (48.76, 50.74, "koi fruits waghera lete hain,"), (50.74, 52.02, "to aap is pe rakh sakte hain."),
    (52.02, 53.12, "Koi dust waghera"), (53.12, 54.24, "neeche nahi jaayegi."), (54.24, 55.62, "*TPE* floor mats,"),
    (56.60, 57.68, "yeh bilkul proper"), (57.68, 58.58, "fitting mein hote hain."), (58.58, 59.76, "Yeh back wala hai,"),
    (59.76, 61.90, "aur yahan pe aap aage dekhenge"), (61.90, 64.18, "to yeh passenger side wala."),
    (64.18, 65.60, "Is ki fitting bohat hi"), (65.60, 67.08, "*accurate* aur proper hoti hai."),
    (67.08, 68.74, "Baaki jo is ki infotainment"), (68.74, 69.96, "screen hai,"),
    (69.96, 71.34, "aur jo is ka instrument cluster hai,"), (71.34, 72.54, "is ke oopar *glass* *protector*"),
    (72.54, 73.70, "hum logon ne lagaya."), (73.70, 75.64, "Ab hum chalte hain driving side ki"),
    (75.64, 76.56, "taraf, aur aap"), (76.56, 77.90, "is ki fitting dekhein,"), (78.25, 79.68, "kis qadar *amazing* hai."),
    (79.68, 81.24, "Aap ne visit karna hai"), (81.24, 83.18, "Asad Autos ki Model Town"),
    (83.18, 84.38, "ya Asad Autos ki *Nawanshehr*"), (84.38, 85.26, "wali branch pe,"), (85.26, 86.56, "ya *asadautos.pk*"),
    (86.56, 87.70, "visit kar ke aap is"), (88.50, 89.76, "BYD Atto 2 ki"), (89.76, 90.42, "koi bhi accessory"),
    (90.42, 91.10, "buy kar sakte hain."), (91.10, 91.76, "*QuikSlide* ke"), (91.76, 92.92, "cars aur shades bhi hote hain."),
    (92.92, 94.40, "Hum PPF bhi kar sakte hain,"), (94.40, 95.06, "UV film bhi,"), (95.06, 96.06, "is ke interior ki bhi"),
    (96.06, 96.80, "ek hamare paas kit hai,"), (97.18, 98.10, "key cover,"), (98.18, 99.50, "aur bhi bohat saari accessories hain."),
    (99.50, 101.04, "Is ka, car ka oopar wala"), (101.04, 102.14, "jo poora cover hota hai,"), (102.14, 102.86, "woh bhi hamare paas"),
    (102.86, 104.30, "microfiber material mein,"), (104.30, 105.40, "*QuikSlide* brand ka."), (105.40, 106.46, "Bohat amazing quality hai."),
    (106.46, 107.42, "To aaj visit karein"), (107.42, 108.62, "*Asad* *Autos.*"), (108.62, 109.10, "Shukriya."),
]
# caption height: wide outdoor shots (face small, high in frame) use a higher line so it sits under the chin
CAP_Y_RANGES = [((2.10, 34.0), 720)]
CAP_Y_DEFAULT = 905

CHIPS = [(9.72, "MUD FLAPS  ·  BYD ATTO 2"), (38.58, "TPE TRUNK MAT"), (54.24, "TPE FLOOR MATS"),
         (71.34, "GLASS PROTECTOR"), (91.10, "QUIKSLIDE"), (104.30, "QUIKSLIDE CAR COVER")]
TAGS = [(3.92, "Model Town, Multan", "top"), (85.26, "asadautos.pk", "mid")]
SFX = [(29.60, "tick"), (34.90, "whoosh"), (85.30, "pop")]

END_CARD = dict(source="IMG_7553.MOV", source_in=0.6, dur=2.6)
