MEDICAL_CATALOGUE = {

    "INPATIENT": {

        "diagnosis": "Pneumonia",

        "diagnosis_code": "J18.9",

        "provider_types": ["HOSPITAL"],

        "duration": (2, 7),

        "services": [
            ("Hospital room charges", None, 2000, 6000),
            ("Physician services", None, 500, 1800),
            ("Chest X-ray", "71046", 200, 700),
            ("Complete blood count", "85025", 100, 400),
            ("Medications", None, 300, 2000),
            ("Respiratory treatment", None, 500, 2500),
            ("Nursing services", None, 500, 2500)
        ]
    },

    "OUTPATIENT": {

        "diagnosis": "Type 2 diabetes",

        "diagnosis_code": "E11.9",

        "provider_types": ["HOSPITAL", "CLINIC"],

        "duration": (0, 0),

        "services": [
            ("Outpatient consultation", "99213", 100, 350),
            ("Hemoglobin A1c test", "83036", 50, 200),
            ("Metabolic panel", "80053", 80, 250),
            ("Diabetes education", None, 100, 400)
        ]
    },

    "EMERGENCY": {

        "diagnosis": "Chest pain",

        "diagnosis_code": "R07.9",

        "provider_types": ["HOSPITAL"],

        "duration": (0, 1),

        "services": [
            ("Emergency department services", None, 500, 3000),
            ("Electrocardiogram", "93000", 100, 500),
            ("Chest X-ray", "71046", 200, 700),
            ("Laboratory investigations", None, 200, 1000),
            ("Emergency medications", None, 100, 800)
        ]
    },

    "DIAGNOSTIC": {

        "diagnosis": "Headache",

        "diagnosis_code": "R51.9",

        "provider_types": [
            "HOSPITAL",
            "DIAGNOSTIC_CENTER"
        ],

        "duration": (0, 0),

        "services": [
            ("CT scan of head without contrast", "70450", 500, 2000),
            ("Radiologist interpretation", None, 100, 400),
            ("Laboratory investigations", None, 100, 500)
        ]
    },

    "PHYSICIAN_VISIT": {

        "diagnosis": "Essential hypertension",

        "diagnosis_code": "I10",

        "provider_types": ["CLINIC", "PHYSICIAN"],

        "duration": (0, 0),

        "services": [
            ("Office consultation", "99213", 100, 400),
            ("Metabolic panel", "80053", 80, 250)
        ]
    },

    "SURGERY": {

        "diagnosis": "Inguinal hernia",

        "diagnosis_code": "K40.90",

        "provider_types": ["HOSPITAL"],

        "duration": (0, 3),

        "services": [
            ("Surgical procedure", None, 3000, 10000),
            ("Anesthesia services", None, 500, 2000),
            ("Operating room charges", None, 1000, 5000),
            ("Hospital facility charges", None, 500, 3000),
            ("Surgical supplies", None, 200, 1500),
            ("Postoperative care", None, 200, 1000)
        ]
    },

    "PHARMACY": {

        "diagnosis": "Hyperlipidemia",

        "diagnosis_code": "E78.5",

        "provider_types": ["PHARMACY"],

        "duration": (0, 0),

        "services": [
            ("Prescription medication", None, 20, 250)
        ]
    },

    "PHYSICAL_THERAPY": {

        "diagnosis": "Lower back pain",

        "diagnosis_code": "M54.50",

        "provider_types": [
            "REHABILITATION_CENTER",
            "CLINIC"
        ],

        "duration": (0, 0),

        "services": [
            ("Physical therapy evaluation", None, 100, 300),
            ("Therapeutic exercises", "97110", 50, 200),
            ("Manual therapy", "97140", 50, 200),
            ("Rehabilitation services", None, 100, 400)
        ]
    }
}