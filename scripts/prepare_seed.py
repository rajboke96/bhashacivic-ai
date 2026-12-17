import os
import re
import unicodedata
import pandas as pd

BMC_CSV = "data/raw/bmc_train.csv"
PEOPLECARE_CSV = "data/raw/peoplecare_combined_v3.csv"
OUTPUT_CSV = "data/seed_complaints.csv"

# Maps Hugging Face civic categories to the Top 5 official Mumbai BMC departments
PC_TO_BMC_DEPT = {
    "Water Problems": "Hydraulic",
    "Cleanliness": "SWM",
    "Electricity Issues": "Electric",
    "Street Lighting": "Electric",
    "Flood Management": "Storm Water Drain",
    "Traffic Problems": "Roads",
}

NON_MUMBAI_CITIES = re.compile(
    r"\b(Jaipur|Bhopal|Jabalpur|Indore|Delhi|Lucknow|Patna|Kanpur|Agra|Varanasi|Pune|Nagpur)\b",
    flags=re.IGNORECASE,
)
PHONE_REGEX = re.compile(r"\b(?:\+91[-\s]?)?[6-9]\d{9}\b")
EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")

def clean_and_localize_text(text: str, ward_label: str) -> str:
    text = unicodedata.normalize("NFC", str(text)).strip()
    text = PHONE_REGEX.sub("[PHONE_REDACTED]", text)
    text = EMAIL_REGEX.sub("[EMAIL_REDACTED]", text)
    area_only = ward_label.split("(")[-1].replace(")", "").strip()
    text = NON_MUMBAI_CITIES.sub(area_only, text)
    return re.sub(r"\s+", " ", text)

# 15 Ground-Truth Anchor Tickets (paired with eval_dataset.csv duplicates)
ANCHOR_TICKETS = [
    {"text": "Main drinking water pipeline has burst near Powai lake and clean water is flooding the street.", "ward": "S (Powai)", "department": "Hydraulic"},
    {"text": "Very low water pressure on Kurla Station Road, no water coming in household taps.", "ward": "L (Kurla-Vidyavihar)", "department": "Hydraulic"},
    {"text": "Booked municipal water tanker two days ago for Powai Hiranandani area but it has not arrived yet.", "ward": "S (Powai)", "department": "Hydraulic"},
    {"text": "Deep potholes on Bandra East main road are causing two-wheelers to skid and crash.", "ward": "H/E (Bandra East)", "department": "Roads"},
    {"text": "Large potholes on Kurla LBS Marg are causing severe daily traffic jams.", "ward": "L (Kurla-Vidyavihar)", "department": "Roads"},
    {"text": "Road surface is badly damaged with deep craters in Malad area.", "ward": "P/N (Malad)", "department": "Roads"},
    {"text": "Garbage collection van has not visited Govandi area for four days, causing foul smell.", "ward": "M/E (Govandi-Mankhurd)", "department": "SWM"},
    {"text": "Municipal sanitation workers have stopped sweeping Malad colony and garbage is piling up.", "ward": "P/N (Malad)", "department": "SWM"},
    {"text": "Trash is accumulating on the streets in Kurla because the garbage truck did not come.", "ward": "L (Kurla-Vidyavihar)", "department": "SWM"},
    {"text": "Streetlights on Kurla LBS Marg have been non-functional for a week leaving the road dark at night.", "ward": "L (Kurla-Vidyavihar)", "department": "Electric"},
    {"text": "Street lamps in Govandi area are broken, making it unsafe to walk at night.", "ward": "M/E (Govandi-Mankhurd)", "department": "Electric"},
    {"text": "Streetlights are completely off in Bandra East causing pitch darkness after sunset.", "ward": "H/E (Bandra East)", "department": "Electric"},
    {"text": "Rainwater and sewage overflow inside Malad subway has blocked traffic movement.", "ward": "P/N (Malad)", "department": "Storm Water Drain"},
    {"text": "Choked sewer line in Kurla is causing dirty drain water to overflow outside homes.", "ward": "L (Kurla-Vidyavihar)", "department": "Storm Water Drain"},
    {"text": "Blocked stormwater drain is causing sewage water to flow onto Bandra road.", "ward": "H/E (Bandra East)", "department": "Storm Water Drain"},
]

def main():
    target_depts = ["Hydraulic", "Roads", "SWM", "Storm Water Drain", "Electric"]

    # 1. Load real BMC operational metadata for Top 5 departments
    bmc_df = pd.read_csv(
        BMC_CSV,
        usecols=["ward_code", "ward_area", "department_assigned", "severity", "resolution_days"],
    )
    bmc_df = bmc_df[bmc_df["department_assigned"].isin(target_depts)].dropna().reset_index(drop=True)
    bmc_df["ward_label"] = bmc_df["ward_code"].astype(str) + " (" + bmc_df["ward_area"].astype(str) + ")"

    bmc_pools = {
        dept: bmc_df[bmc_df["department_assigned"] == dept].sample(n=120, random_state=42).reset_index(drop=True)
        for dept in target_depts
    }

    # 2. Load & filter Hugging Face multilingual civic complaints
    pc_df = pd.read_csv(PEOPLECARE_CSV).dropna(subset=["text", "category"])
    pc_df = pc_df[pc_df["category"].isin(PC_TO_BMC_DEPT.keys())].drop_duplicates(subset=["text"]).reset_index(drop=True)
    pc_df["mapped_dept"] = pc_df["category"].map(PC_TO_BMC_DEPT)

    rows = []
    # IDs 1..15: Ground-truth anchor tickets
    for item in ANCHOR_TICKETS:
        rows.append({
            "text": clean_and_localize_text(item["text"], item["ward"]),
            "ward": item["ward"],
            "department": item["department"],
            "severity": "High",
            "sla_days": 7,
            "source": "BMC_Anchor",
        })

    # IDs 16..N: Civic complaints paired with real BMC ward & SLA records + direct ground-truth department
    for dept in target_depts:
        dept_pc = pc_df[(pc_df["mapped_dept"] == dept) & (pc_df["text"].str.len().between(15, 350))]
        sampled = dept_pc.sample(n=min(97, len(dept_pc)), random_state=42).reset_index(drop=True)
        pool = bmc_pools[dept]

        for idx, row in sampled.iterrows():
            bmc_record = pool.iloc[idx % len(pool)]
            ward = bmc_record["ward_label"]
            rows.append({
                "text": clean_and_localize_text(row["text"], ward),
                "ward": ward,
                "department": dept,
                "severity": str(bmc_record["severity"]),
                "sla_days": int(bmc_record["resolution_days"]),
                "source": "CivicAssist_HF",
            })

    out_df = pd.DataFrame(rows)
    out_df.insert(0, "id", range(1, len(out_df) + 1))
    os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)
    out_df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")

    print(f"Saved {len(out_df)} fused Mumbai BMC rows across {out_df['ward'].nunique()} wards to {OUTPUT_CSV}.")
    print("Department distribution:\n", out_df["department"].value_counts().to_dict())

if __name__ == "__main__":
    main()
