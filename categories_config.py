"""
categories_config.py
====================
Central configuration for ALL domains, subcategories, search queries,
CLIP prompts, and display metadata.

Every pipeline script imports from here — one place to add/remove categories.
"""

# ══════════════════════════════════════════════════════════════════════
# DOMAIN HIERARCHY
# ══════════════════════════════════════════════════════════════════════
# Structure: { domain_key: { "label": ..., "icon": ..., "subcategories": { ... } } }
# Each subcategory: { "search_queries": [...], "clip_prompt": "...", "icon": "..." }


DOMAINS = {
    # ── 1. Medical Imaging ────────────────────────────────────────────
    "medical_imaging": {
        "label": "Medical Imaging",
        "icon": "🏥",
        "min_resolution": (256, 256),   # medical images can be small
        "subcategories": {
            "xray_chest": {
                "icon": "🫁",
                "search_queries": [
                    "chest x-ray radiology image",
                    "chest radiograph PA view",
                    "lung xray medical scan",
                    "thorax x-ray high quality"
                ],
                "clip_prompt": "a chest x-ray radiograph showing lungs and ribcage"
            },
            "xray_hand": {
                "icon": "🖐️",
                "search_queries": [
                    "hand x-ray radiology image",
                    "hand bone x-ray medical",
                    "finger fracture xray scan",
                    "wrist x-ray radiograph"
                ],
                "clip_prompt": "an x-ray image of a human hand showing bones"
            },
            "ct_scan_brain": {
                "icon": "🧠",
                "search_queries": [
                    "brain CT scan axial view",
                    "head CT computed tomography",
                    "brain CT slice medical image",
                    "cranial CT scan radiology"
                ],
                "clip_prompt": "a CT scan image of a brain in axial view"
            },
            "ct_scan_abdomen": {
                "icon": "🫃",
                "search_queries": [
                    "abdominal CT scan medical",
                    "abdomen CT contrast image",
                    "liver CT scan radiology",
                    "abdominal computed tomography"
                ],
                "clip_prompt": "a CT scan image of the abdomen showing internal organs"
            },
            "histopathology_tissue": {
                "icon": "🔬",
                "search_queries": [
                    "histopathology slide microscope image",
                    "tissue biopsy pathology stain",
                    "H&E stained histology slide",
                    "histopathology cancer tissue sample"
                ],
                "clip_prompt": "a histopathology tissue slide under microscope with H&E stain"
            },
            "mri_scan": {
                "icon": "🧲",
                "search_queries": [
                    "MRI brain scan sagittal view",
                    "magnetic resonance imaging medical",
                    "MRI knee joint scan image",
                    "MRI spine medical imaging"
                ],
                "clip_prompt": "an MRI scan image showing body anatomy in grayscale"
            },
            "ultrasound": {
                "icon": "📡",
                "search_queries": [
                    "ultrasound medical image scan",
                    "fetal ultrasound sonogram",
                    "abdominal ultrasound image",
                    "echocardiogram heart ultrasound"
                ],
                "clip_prompt": "an ultrasound sonogram medical image"
            },
        }
    },

    # ── 2. Legal Documents ────────────────────────────────────────────
    "legal_documents": {
        "label": "Legal Document Annotation",
        "icon": "⚖️",
        "min_resolution": (512, 512),
        "subcategories": {
            "contract": {
                "icon": "📄",
                "search_queries": [
                    "legal contract document page",
                    "business agreement contract scan",
                    "signed contract document image",
                    "employment contract sample document"
                ],
                "clip_prompt": "a scanned legal contract document with clauses and signatures"
            },
            "case_law": {
                "icon": "🔎",
                "search_queries": [
                    "court case law document page",
                    "legal case judgment document",
                    "supreme court ruling document",
                    "case law report judicial decision"
                ],
                "clip_prompt": "a legal case law document with judicial text and citations"
            },
            "court_order": {
                "icon": "🏛️",
                "search_queries": [
                    "court order official document",
                    "judicial court order legal paper",
                    "court decree document scan",
                    "restraining order court document"
                ],
                "clip_prompt": "an official court order document with stamps and legal text"
            },
            "legal_notice": {
                "icon": "📋",
                "search_queries": [
                    "legal notice letter document",
                    "cease and desist letter sample",
                    "legal notice demand letter",
                    "legal notice formal communication"
                ],
                "clip_prompt": "a formal legal notice letter or demand document"
            },
            "affidavit": {
                "icon": "✍️",
                "search_queries": [
                    "affidavit sworn statement document",
                    "notarized affidavit document",
                    "affidavit legal declaration scan",
                    "sworn affidavit form template"
                ],
                "clip_prompt": "a sworn affidavit document with notary stamp"
            },
            "patent_document": {
                "icon": "💡",
                "search_queries": [
                    "patent application document page",
                    "patent specification drawings",
                    "US patent document first page",
                    "patent claims description document"
                ],
                "clip_prompt": "a patent application document with technical drawings and claims"
            },
        }
    },

    # ── 3. Agriculture AI ─────────────────────────────────────────────
    "agriculture_ai": {
        "label": "Agricultural AI",
        "icon": "🌾",
        "min_resolution": (512, 512),
        "subcategories": {
            "crop_disease_leaf": {
                "icon": "🍂",
                "search_queries": [
                    "crop disease infected leaf close up",
                    "plant leaf disease agricultural",
                    "tomato leaf blight disease photo",
                    "rice blast leaf fungus disease",
                    "wheat rust disease leaf image"
                ],
                "clip_prompt": "a diseased crop leaf with visible spots or discoloration"
            },
            "healthy_crop": {
                "icon": "🌱",
                "search_queries": [
                    "healthy green crop field photo",
                    "healthy rice paddy field",
                    "vibrant wheat crop healthy plant",
                    "fresh green vegetable crop garden"
                ],
                "clip_prompt": "a healthy green crop plant growing in a field"
            },
            "drone_field_view": {
                "icon": "🛸",
                "search_queries": [
                    "agricultural drone aerial view farm",
                    "drone photography crop field",
                    "aerial view farmland agriculture",
                    "precision agriculture drone image"
                ],
                "clip_prompt": "an aerial drone view of agricultural farmland showing crop patterns"
            },
            "soil_analysis": {
                "icon": "🪨",
                "search_queries": [
                    "soil sample testing agriculture",
                    "soil texture close up photo",
                    "soil quality analysis image",
                    "soil erosion agricultural land"
                ],
                "clip_prompt": "a close-up image of soil or soil sample for agricultural analysis"
            },
            "pest_insect": {
                "icon": "🐛",
                "search_queries": [
                    "agricultural pest insect crop damage",
                    "farm pest beetle caterpillar",
                    "insect crop damage close up",
                    "aphid pest on plant leaf"
                ],
                "clip_prompt": "an agricultural pest insect on a crop plant"
            },
            "weed_detection": {
                "icon": "🌿",
                "search_queries": [
                    "weed plant growing in crop field",
                    "weed detection agriculture photo",
                    "invasive weed among crops",
                    "weed identification farming"
                ],
                "clip_prompt": "weeds growing among crop plants in an agricultural field"
            },
        }
    },

    # ── 4. Retail / E-commerce ────────────────────────────────────────
    "retail_ecommerce": {
        "label": "Retail / E-commerce",
        "icon": "🛒",
        "min_resolution": (1024, 1024),
        "subcategories": {
            "tshirt": {
                "icon": "👕",
                "search_queries": [
                    "t-shirt fashion product photo",
                    "men tshirt catalog image white background",
                    "women casual t-shirt fashion"
                ],
                "clip_prompt": "a t-shirt or casual top clothing item"
            },
            "jeans": {
                "icon": "👖",
                "search_queries": [
                    "denim jeans product photo",
                    "blue jeans fashion catalog",
                    "slim fit jeans clothing"
                ],
                "clip_prompt": "a pair of jeans or denim trousers"
            },
            "kurti": {
                "icon": "👗",
                "search_queries": [
                    "kurti Indian ethnic tunic",
                    "women kurti fashion photo",
                    "designer kurti catalog image"
                ],
                "clip_prompt": "a kurti or Indian-style tunic top"
            },
            "saree": {
                "icon": "🥻",
                "search_queries": [
                    "saree Indian traditional draped garment",
                    "designer saree fashion photo",
                    "silk saree catalog image"
                ],
                "clip_prompt": "a saree or Indian traditional draped garment"
            },
            "hoodie": {
                "icon": "🧥",
                "search_queries": [
                    "hoodie sweatshirt fashion product",
                    "pullover hoodie streetwear",
                    "winter hoodie clothing catalog"
                ],
                "clip_prompt": "a hoodie or sweatshirt with a hood"
            },
            "jacket": {
                "icon": "🧥",
                "search_queries": [
                    "jacket outerwear fashion photo",
                    "leather jacket product image",
                    "winter jacket coat catalog"
                ],
                "clip_prompt": "a jacket, blazer, or outerwear garment"
            },
            "sneakers": {
                "icon": "👟",
                "search_queries": [
                    "sneakers athletic shoes product photo",
                    "running shoes fashion catalog",
                    "casual sneakers footwear"
                ],
                "clip_prompt": "a pair of sneakers or casual athletic shoes"
            },
            "handbag": {
                "icon": "👜",
                "search_queries": [
                    "handbag purse fashion product photo",
                    "luxury handbag catalog image",
                    "women handbag accessory fashion"
                ],
                "clip_prompt": "a handbag, purse, or fashion bag"
            },
            "watch": {
                "icon": "⌚",
                "search_queries": [
                    "wristwatch fashion product photo",
                    "luxury watch catalog image",
                    "men wristwatch accessory"
                ],
                "clip_prompt": "a wristwatch or fashion timepiece"
            },
            "sunglasses": {
                "icon": "🕶️",
                "search_queries": [
                    "sunglasses fashion product photo",
                    "designer sunglasses catalog",
                    "aviator sunglasses eyewear"
                ],
                "clip_prompt": "a pair of sunglasses or fashion eyewear"
            },
            "perfume": {
                "icon": "🧴",
                "search_queries": [
                    "perfume bottle product photo",
                    "luxury fragrance bottle catalog",
                    "designer perfume photography"
                ],
                "clip_prompt": "a perfume bottle or fragrance product"
            },
        }
    },

    # ── 5. Video Surveillance ─────────────────────────────────────────
    "video_surveillance": {
        "label": "Video Surveillance / Security",
        "icon": "📹",
        "min_resolution": (320, 240),   # CCTV is often low-res
        "subcategories": {
            "person_walking": {
                "icon": "🚶",
                "search_queries": [
                    "CCTV footage person walking",
                    "surveillance camera pedestrian",
                    "security camera person outdoor",
                    "CCTV security footage walking"
                ],
                "clip_prompt": "a CCTV security camera image showing a person walking"
            },
            "vehicle_car": {
                "icon": "🚗",
                "search_queries": [
                    "CCTV car vehicle surveillance",
                    "security camera parked car",
                    "traffic cam vehicle footage",
                    "parking lot CCTV car image"
                ],
                "clip_prompt": "a security camera image showing a vehicle or car"
            },
            "license_plate": {
                "icon": "🔢",
                "search_queries": [
                    "license plate recognition image",
                    "car number plate close up",
                    "ANPR license plate camera",
                    "vehicle registration plate photo"
                ],
                "clip_prompt": "a close-up image of a vehicle license plate"
            },
            "crowd_scene": {
                "icon": "👥",
                "search_queries": [
                    "crowd surveillance CCTV image",
                    "public gathering security camera",
                    "crowded place surveillance footage",
                    "crowd monitoring security view"
                ],
                "clip_prompt": "a surveillance image of a crowd or group of people"
            },
            "suspicious_activity": {
                "icon": "⚠️",
                "search_queries": [
                    "suspicious person CCTV footage",
                    "theft surveillance camera image",
                    "security alert suspicious behavior",
                    "break-in caught on security camera"
                ],
                "clip_prompt": "a security camera image showing suspicious or unusual activity"
            },
            "parking_lot": {
                "icon": "🅿️",
                "search_queries": [
                    "parking lot surveillance camera",
                    "underground parking CCTV view",
                    "parking garage security camera",
                    "outdoor parking aerial CCTV"
                ],
                "clip_prompt": "a security camera view of a parking lot with vehicles"
            },
        }
    },

    # ── 6. Robotics / 3D ─────────────────────────────────────────────
    "robotics_3d": {
        "label": "Robotics / 3D Sensor Data",
        "icon": "🤖",
        "min_resolution": (256, 256),
        "subcategories": {
            "depth_map": {
                "icon": "🌈",
                "search_queries": [
                    "depth map image RGB-D sensor",
                    "depth estimation colormap image",
                    "depth map 3D scene visualization",
                    "Intel RealSense depth image"
                ],
                "clip_prompt": "a depth map or depth estimation image with color-coded distances"
            },
            "point_cloud_render": {
                "icon": "☁️",
                "search_queries": [
                    "3D point cloud visualization render",
                    "LiDAR point cloud colored image",
                    "3D scanning point cloud data",
                    "point cloud reconstruction image"
                ],
                "clip_prompt": "a 3D point cloud rendering or LiDAR scan visualization"
            },
            "warehouse_robot": {
                "icon": "📦",
                "search_queries": [
                    "warehouse robot autonomous AGV",
                    "Amazon warehouse robot picking",
                    "logistics robot warehouse floor",
                    "autonomous mobile robot warehouse"
                ],
                "clip_prompt": "a robot operating in a warehouse or logistics environment"
            },
            "industrial_arm": {
                "icon": "🦾",
                "search_queries": [
                    "industrial robot arm factory",
                    "robotic arm manufacturing assembly",
                    "6-axis robot arm welding",
                    "KUKA ABB robot arm industrial"
                ],
                "clip_prompt": "an industrial robotic arm in a factory or manufacturing setting"
            },
            "lidar_scan": {
                "icon": "📡",
                "search_queries": [
                    "LiDAR scan environment 3D",
                    "LiDAR autonomous driving point cloud",
                    "LiDAR building scan outdoor",
                    "LiDAR sensor data visualization"
                ],
                "clip_prompt": "a LiDAR scan or 3D laser scanning data visualization"
            },
            "object_grasp": {
                "icon": "🤏",
                "search_queries": [
                    "robot grasping object manipulation",
                    "robotic gripper picking object",
                    "robot hand grasping demo",
                    "contact graspnet object grasp"
                ],
                "clip_prompt": "a robot or robotic gripper grasping an object"
            },
        }
    },

    # ── 7. Low-Resource Languages ─────────────────────────────────────
    "low_resource_languages": {
        "label": "Low-Resource Languages (OCR/LLM)",
        "icon": "🔤",
        "min_resolution": (256, 256),
        "subcategories": {
            "devanagari_text": {
                "icon": "🇮🇳",
                "search_queries": [
                    "Hindi Devanagari text handwritten",
                    "Devanagari script document page",
                    "Hindi newspaper text scan",
                    "Sanskrit Devanagari manuscript"
                ],
                "clip_prompt": "text written in Devanagari (Hindi/Sanskrit) script"
            },
            "arabic_text": {
                "icon": "🇸🇦",
                "search_queries": [
                    "Arabic text handwritten calligraphy",
                    "Arabic document page scan",
                    "Arabic script newspaper article",
                    "Arabic manuscript historical"
                ],
                "clip_prompt": "text written in Arabic script"
            },
            "bengali_text": {
                "icon": "🇧🇩",
                "search_queries": [
                    "Bengali text document handwritten",
                    "Bangla script page image",
                    "Bengali newspaper scan",
                    "Bengali handwriting sample"
                ],
                "clip_prompt": "text written in Bengali or Bangla script"
            },
            "tamil_text": {
                "icon": "🇱🇰",
                "search_queries": [
                    "Tamil text document handwritten",
                    "Tamil script page scan",
                    "Tamil newspaper article image",
                    "Tamil language manuscript"
                ],
                "clip_prompt": "text written in Tamil script"
            },
            "urdu_text": {
                "icon": "🇵🇰",
                "search_queries": [
                    "Urdu text Nastaliq script document",
                    "Urdu handwritten page scan",
                    "Urdu newspaper article image",
                    "Urdu calligraphy nastaliq"
                ],
                "clip_prompt": "text written in Urdu Nastaliq script"
            },
            "telugu_text": {
                "icon": "🇮🇳",
                "search_queries": [
                    "Telugu text document handwritten",
                    "Telugu script page scan image",
                    "Telugu newspaper article",
                    "Telugu language manuscript sample"
                ],
                "clip_prompt": "text written in Telugu script"
            },
        }
    },
}


# ══════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS (used by all pipeline scripts)
# ══════════════════════════════════════════════════════════════════════

def get_all_domains() -> list:
    """Returns list of domain keys."""
    return list(DOMAINS.keys())


def get_all_subcategories(domain: str = None) -> list:
    """Returns flat list of subcategory keys, optionally filtered by domain."""
    result = []
    if domain:
        d = DOMAINS.get(domain, {})
        result = list(d.get("subcategories", {}).keys())
    else:
        for d_key, d_data in DOMAINS.items():
            for sub_key in d_data.get("subcategories", {}):
                result.append(f"{d_key}/{sub_key}")
    return result


def get_flat_categories() -> list:
    """Returns flat list of all subcategory keys (without domain prefix)."""
    result = []
    for d_data in DOMAINS.values():
        for sub_key in d_data.get("subcategories", {}):
            result.append(sub_key)
    return result


def get_clip_prompts() -> dict:
    """Returns {subcategory_key: clip_prompt} for all subcategories."""
    prompts = {}
    for d_data in DOMAINS.values():
        for sub_key, sub_data in d_data.get("subcategories", {}).items():
            prompts[sub_key] = sub_data["clip_prompt"]
    return prompts


def get_search_queries(subcategory: str) -> list:
    """Returns search queries for a given subcategory key."""
    for d_data in DOMAINS.values():
        if subcategory in d_data.get("subcategories", {}):
            return d_data["subcategories"][subcategory]["search_queries"]
    return [subcategory.replace("_", " ")]


def get_domain_for_subcategory(subcategory: str) -> str:
    """Returns the domain key for a given subcategory."""
    for d_key, d_data in DOMAINS.items():
        if subcategory in d_data.get("subcategories", {}):
            return d_key
    return "unknown"


def get_min_resolution(domain: str) -> tuple:
    """Returns minimum resolution for a domain."""
    return DOMAINS.get(domain, {}).get("min_resolution", (512, 512))


def get_icon(domain: str = None, subcategory: str = None) -> str:
    """Returns emoji icon."""
    if subcategory:
        for d_data in DOMAINS.values():
            if subcategory in d_data.get("subcategories", {}):
                return d_data["subcategories"][subcategory]["icon"]
    if domain:
        return DOMAINS.get(domain, {}).get("icon", "📁")
    return "📁"


def get_category_count() -> int:
    """Total number of subcategories across all domains."""
    return sum(len(d.get("subcategories", {})) for d in DOMAINS.values())


def get_domain_summary() -> list:
    """Returns list of {key, label, icon, count} for each domain."""
    return [
        {
            "key":   d_key,
            "label": d_data["label"],
            "icon":  d_data["icon"],
            "count": len(d_data.get("subcategories", {}))
        }
        for d_key, d_data in DOMAINS.items()
    ]


# Quick test
if __name__ == "__main__":
    print(f"\n{'='*60}")
    print(f"  AutoLabel Platform — {get_category_count()} categories in {len(DOMAINS)} domains")
    print(f"{'='*60}\n")
    for d in get_domain_summary():
        print(f" {d['icon']}  {d['label']}: {d['count']} subcategories")
        for sub_key in get_all_subcategories(d["key"]):
            icon = get_icon(subcategory=sub_key)
            print(f"     {icon} {sub_key}")
    print()
