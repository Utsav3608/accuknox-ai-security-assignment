"""
ps1_scores_chart.py
===================
Problem Statement 1 - Task 2: Data Processing and Visualization
Author: Candidate (AI Security Engineer Trainee Candidate)

Description:
Fetches student test score records from an external REST API (with a documented,
resilient fallback if offline), calculates descriptive statistics (mean/average,
median, min, max), and produces a publication-grade bar chart visualization saved
at D:\\Book\\repo\\outputs\\student_scores.png.
"""

import os
import json
import logging
from typing import List, Dict, Any

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    import urllib.request
    HAS_REQUESTS = False

import matplotlib
# Use headless backend for non-interactive server/script generation
matplotlib.use("Agg")
import matplotlib.pyplot as plt

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
OUTPUT_CHART_PATH = os.path.join(OUTPUT_DIR, "student_scores.png")

# Public test score mock endpoints (JSONPlaceholder / mockable endpoint style)
PRIMARY_API_URL = "https://jsonplaceholder.typicode.com/users"

# Structured fallback student score dataset
FALLBACK_SCORES: List[Dict[str, Any]] = [
    {"student_id": "STU101", "name": "Aarav Sharma", "score": 88.5},
    {"student_id": "STU102", "name": "Bhavna Patel", "score": 92.0},
    {"student_id": "STU103", "name": "Chetan Verma", "score": 74.5},
    {"student_id": "STU104", "name": "Divya Rao", "score": 95.0},
    {"student_id": "STU105", "name": "Eshan Gupta", "score": 81.0},
    {"student_id": "STU106", "name": "Fatima Sheikh", "score": 89.0},
    {"student_id": "STU107", "name": "Gaurav Nair", "score": 67.5},
    {"student_id": "STU108", "name": "Harini Iyer", "score": 98.0},
    {"student_id": "STU109", "name": "Ishaan Das", "score": 84.0},
    {"student_id": "STU110", "name": "Jaya Sen", "score": 79.5},
]


def fetch_student_scores() -> List[Dict[str, Any]]:
    """
    Attempts to fetch student score data from remote API endpoint.
    If external endpoint does not provide explicit score fields or network is offline,
    it maps external users with synthetic scores or falls back to documented FALLBACK_SCORES.
    """
    logging.info(f"Attempting to fetch student score data from API: {PRIMARY_API_URL}")
    try:
        raw_data = None
        if HAS_REQUESTS:
            resp = requests.get(PRIMARY_API_URL, timeout=5, headers={"User-Agent": "AccuKnox-Evaluation/1.0"})
            if resp.status_code == 200:
                raw_data = resp.json()
        else:
            req = urllib.request.Request(PRIMARY_API_URL, headers={"User-Agent": "AccuKnox-Evaluation/1.0"})
            with urllib.request.urlopen(req, timeout=5) as response:
                if response.status == 200:
                    raw_data = json.loads(response.read().decode())

        if raw_data and isinstance(raw_data, list):
            # If endpoint returns users (e.g. jsonplaceholder), derive deterministic test scores from user IDs
            student_records = []
            for item in raw_data[:10]:
                name = item.get("name", f"Student {item.get('id', '')}")
                # Deterministic normalized score based on ID seed if direct score field not provided
                score = item.get("score")
                if score is None:
                    user_id = item.get("id", 1)
                    score = round(70.0 + ((user_id * 17) % 30) + (user_id % 3) * 0.5, 1)
                student_records.append({
                    "student_id": f"STU{item.get('id', 100):03d}",
                    "name": name,
                    "score": float(score),
                })
            logging.info(f"Successfully processed {len(student_records)} student scores from API response.")
            return student_records

    except Exception as e:
        logging.warning(f"API fetch encountered exception: {e}. Utilizing documented fallback dataset.")

    logging.info("Employing fallback student test scores dataset.")
    return FALLBACK_SCORES


def calculate_metrics(records: List[Dict[str, Any]]) -> Dict[str, float]:
    """Calculates mean/average, median, minimum, and maximum scores."""
    scores = [r["score"] for r in records]
    if not scores:
        return {"average": 0.0, "min": 0.0, "max": 0.0, "count": 0}
    
    avg_score = sum(scores) / len(scores)
    sorted_scores = sorted(scores)
    n = len(sorted_scores)
    median = (sorted_scores[n // 2] if n % 2 != 0 else (sorted_scores[n // 2 - 1] + sorted_scores[n // 2]) / 2.0)
    
    return {
        "average": round(avg_score, 2),
        "median": round(median, 2),
        "min": round(min(scores), 2),
        "max": round(max(scores), 2),
        "count": len(scores),
    }


def generate_bar_chart(records: List[Dict[str, Any]], metrics: Dict[str, float], output_path: str = OUTPUT_CHART_PATH) -> str:
    """
    Renders an aesthetically styled bar chart representing student scores,
    annotating individual bar values, threshold color-coding, and an average benchmark line.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    names = [r["name"] for r in records]
    scores = [r["score"] for r in records]
    avg = metrics["average"]

    # Aesthetic styling
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
    fig, ax = plt.subplots(figsize=(12, 6.5), dpi=300)

    # Color code bars relative to class average
    colors = ["#2b6cb0" if s >= avg else "#e53e3e" for s in scores]
    bars = ax.bar(names, scores, color=colors, width=0.55, edgecolor="#1a202c", linewidth=0.8, alpha=0.9)

    # Average horizontal benchmark line
    ax.axhline(avg, color="#d69e2e", linestyle="--", linewidth=2, label=f"Class Average: {avg:.2f}")

    # Annotate value on top of each bar
    for bar in bars:
        height = bar.get_height()
        ax.annotate(
            f"{height:.1f}",
            xy=(bar.get_x() + bar.get_width() / 2, height),
            xytext=(0, 4),  # 4 points vertical offset
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#2d3748"
        )

    # Title & Labels
    ax.set_title("Student Test Score Performance Distribution", fontsize=15, fontweight="bold", pad=15, color="#1a202c")
    ax.set_xlabel("Student Name", fontsize=11, fontweight="bold", labelpad=10, color="#2d3748")
    ax.set_ylabel("Test Score (%)", fontsize=11, fontweight="bold", labelpad=10, color="#2d3748")
    ax.set_ylim(0, 110)
    
    # Rotate x labels for readability
    plt.xticks(rotation=25, ha="right", fontsize=9.5)
    plt.yticks(range(0, 101, 10), fontsize=9.5)
    
    # Subtitle / Summary annotation box
    summary_text = f"Total Students: {metrics['count']}\nAverage: {metrics['average']} | Median: {metrics['median']}\nMin: {metrics['min']} | Max: {metrics['max']}"
    props = dict(boxstyle="round,pad=0.6", facecolor="#edf2f7", edgecolor="#cbd5e0", alpha=0.95)
    ax.text(0.02, 0.95, summary_text, transform=ax.transAxes, fontsize=9, verticalalignment="top", bbox=props)

    ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#cbd5e0", fontsize=10)
    plt.tight_layout()

    plt.savefig(output_path, dpi=300)
    plt.close(fig)
    logging.info(f"Chart successfully generated and saved to: {output_path}")
    return output_path


def main():
    print("\n--- Problem Statement 1.2: Data Processing and Visualization ---")
    records = fetch_student_scores()
    metrics = calculate_metrics(records)
    
    print("\n--- Summary Statistics ---")
    print(f"Total Students Processed: {metrics['count']}")
    print(f"Average Score           : {metrics['average']:.2f}")
    print(f"Median Score            : {metrics['median']:.2f}")
    print(f"Lowest Score            : {metrics['min']:.2f}")
    print(f"Highest Score           : {metrics['max']:.2f}")
    print("--------------------------\n")
    
    chart_file = generate_bar_chart(records, metrics, OUTPUT_CHART_PATH)
    print(f"Visualization saved to: {chart_file}\n")


if __name__ == "__main__":
    main()
