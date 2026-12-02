"""Edit decision list for the BYD Atto 2 walkaround reel (storyboards/byd-atto2-walkaround.md).

Times are seconds in the RAW main clip IMG_7580.MOV. Each segment keeps that stretch of your voice.
`text`: Roman Urdu caption. '/' splits caption chunks, *word* = lime keyword.
`video`: optional list of (raw_from, raw_to, source, source_in) picture overrides (B-roll over your voice).
          source 'MAIN' = another part of the main clip.
`zoom`:   slow push-in amount for this segment (0.03-0.04 = 3-4%).
`chip`:   (label, delay_seconds) lime label chip.
`tag`:    (text, delay) small lime text tag.
"""

MAIN = "IMG_7580.MOV"

HOOK_HEADLINE = r"Naye {\1c&H30D5C6&}Atto 2{\1c&HFFFFFF&} pe\Nyeh kya ho gaya?"

SEGMENTS = [
    # HOOK - no captions, headline only (rule 6)
    dict(a=24.23, b=28.14, text=None, hook=True),
    # Scene 1 - intro
    dict(a=2.10, b=6.01, text="Is waqt *BYD* *Atto* *2* / hamare Model Town / wale store pe / aaya hua hai",
         zoom=0.04, tag=("Model Town, Multan", 0.2), cap_y=700),
    # Scene 2 - mud flaps
    dict(a=6.63, b=10.50, text="Is ke andar hum ne / kuch cheezein / install ki hain, / jaise ke yeh ek / *mud* *flaps* hai",
         chip=("MUD FLAPS  ·  BYD ATTO 2", 3.0)),
    dict(a=10.96, b=14.15, text="for BYD Atto 2. / Yeh bilkul / *precisely*"),
    dict(a=14.70, b=16.12, text="designed fitting."),
    dict(a=19.94, b=20.47, text="Yeh back wala"),
    dict(a=20.94, b=21.66, text="aur yeh front wala."),
    dict(a=22.09, b=23.12, text="Is ka bohat zyada / *faida* hota hai."),
    dict(a=28.60, b=32.75, text="Yeh lagwane ke baad / *keechar* se / bach jaati hai / aap ki gaari, / mud waghera nahi urta.",
         video=[(30.90, 32.75, "MAIN", 12.30)], sfx=[("tick", 1.55)]),
    # Scene 3 - trunk mat
    dict(a=33.62, b=36.26, text="Is ke baad / hum chalte hain / jaldi se / *trunk* ki taraf.", sfx=[("whoosh", 1.6)]),
    dict(a=36.85, b=38.11, text="Is ke andar / hum ne yeh"),
    dict(a=38.68, b=42.02, text="ek *TPE* material ka / Atto 2 ka",
         video=[(38.68, 40.40, "IMG_7499.MOV", 2.5)], chip=("TPE TRUNK MAT", 0.25)),
    dict(a=43.23, b=46.72, text="trunk mat bhi daala hai. / Is ka bara faida hai, / koi bhi liquid / wali cheez,"),
    dict(a=49.81, b=51.67, text="fruits waghera / lete hain to / aap is pe / rakh sakte hain."),
    dict(a=52.12, b=55.65, text="Koi dust neeche / nahi jaayegi. / *TPE* floor mats,",
         video=[(52.12, 54.20, "IMG_7503.MOV", 1.5)]),
    # Scene 4 - floor mats
    dict(a=56.74, b=59.80, text="yeh bilkul / proper fitting / mein hote hain. / Yeh back wala hai,",
         chip=("TPE FLOOR MATS", 0.2)),
    dict(a=62.85, b=63.93, text="yeh passenger / side wala.", video=[(62.85, 63.93, "IMG_7495.MOV", 1.2)]),
    dict(a=64.72, b=66.65, text="Is ki fitting / bohat hi *accurate* / aur proper hoti hai.", zoom=0.03),
    # Scene 5 - screen + cluster protector
    dict(a=67.12, b=69.13, text="Baaki jo is ki / infotainment / screen hai", video=[(67.12, 69.13, "IMG_7565.MOV", 2.0)]),
    dict(a=69.51, b=73.26, text="aur jo is ka / instrument cluster hai, / is ke oopar / *glass* *protector* / hum logon ne lagaya.",
         video=[(69.51, 71.34, "IMG_7574.MOV", 1.0), (71.34, 73.26, "IMG_7555.MOV", 6.0)],
         chip=("GLASS PROTECTOR", 1.9)),
    dict(a=76.21, b=76.94, text="Aur aap is"),
    dict(a=77.34, b=77.92, text="ki fitting dekhein,"),
    dict(a=78.36, b=79.68, text="kis qadar / *amazing* hai."),
    # Scene 6 - CTA
    dict(a=79.68, b=85.06, text="Aap ne visit karna hai / Asad Autos ki / Model Town / ya Asad Autos ki / *Nawanshehr* / wali branch pe,",
         zoom=0.04),
    dict(a=85.41, b=87.56, text="ya *asadautos.pk* / visit kar ke aap is", tag=("asadautos.pk", 0.15), sfx=[("pop", 0.15)]),
    dict(a=88.25, b=91.64, text="BYD Atto 2 ki / koi bhi accessory / buy kar sakte hain."),
    # Scene 7 - key cover + QuikSlide car cover
    dict(a=97.30, b=97.88, text="Key cover,", video=[(97.30, 97.88, "IMG_7570.MOV", 1.5)]),
    dict(a=99.94, b=101.60, text="car ka oopar wala / jo poora cover hota hai,"),
    dict(a=102.80, b=106.46, text="microfiber material mein, / *QuikSlide* brand ka. / Bohat amazing / quality hai.",
         zoom=0.03, chip=("QUIKSLIDE CAR COVER", 1.2)),
    dict(a=106.46, b=108.94, text="To aaj visit karein / *Asad* *Autos.* / Shukriya."),
]

END_CARD = dict(source="IMG_7553.MOV", source_in=0.6, dur=2.6)
