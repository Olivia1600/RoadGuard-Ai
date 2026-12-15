from __future__ import annotations

from typing import Any, Dict, List


SEVERITY_SLA: Dict[str, Dict[str, str]] = {
    "CRITICAL": {
        "response_window": "Immediate (< 24 hours)",
        "priority_label": "Emergency Hazard",
        "traffic_action": "Place reflective warning cones/barricades 15–25 m ahead of the defect and reduce lane speed to 20 km/h.",
    },
    "HIGH": {
        "response_window": "Urgent (24–72 hours)",
        "priority_label": "High-Priority Structural Defect",
        "traffic_action": "Mark perimeter with high-visibility paint/cones and schedule priority crew dispatch.",
    },
    "MEDIUM": {
        "response_window": "Scheduled (Within 7 days)",
        "priority_label": "Moderate Surface Deterioration",
        "traffic_action": "Monitor for water pooling and include in the weekly corridor maintenance batch.",
    },
    "LOW": {
        "response_window": "Routine (14–30 days)",
        "priority_label": "Early-Stage Surface Wear",
        "traffic_action": "Log for preventive sealing before monsoon or freeze-thaw expansion.",
    },
}


CATEGORY_GUIDELINES: Dict[str, Dict[str, Any]] = {
    "pothole": {
        "plain_summary": "A bowl-shaped cavity in the asphalt surface that can damage vehicle suspension, cause sudden swerving, and expand rapidly when water enters the base layer.",
        "citizen_safety": [
            "Avoid sudden braking or sharp swerving if traffic is close behind; maintain extra following distance.",
            "Do not drive through water-filled potholes at speed—standing water hides the true cavity edges.",
            "Report exact GPS location so night-time reflective signage can be deployed if severity is HIGH or CRITICAL.",
        ],
        "repair_steps": [
            "1. Perimeter Squaring: Saw-cut or square the pothole edges into sound, uncracked asphalt to prevent edge raveling.",
            "2. Debris & Moisture Removal: Remove loose aggregate, mud, and standing water using compressed air or a heat lance.",
            "3. Tack Coat Application: Apply a uniform bitumen emulsion tack coat on the vertical walls and base for bonding.",
            "4. Asphalt Placement: Fill with Hot-Mix Asphalt (HMA) in lifts (or polymer-modified cold patch for emergency wet-weather sealing).",
            "5. Compaction & Crown Check: Compact with a vibratory plate/roller until flush (or +3 mm crown) with surrounding pavement.",
        ],
        "preventive_measures": [
            "Inspect roadside storm drains within 30 m—blocked drainage is the #1 root cause of recurring potholes.",
            "Seal adjacent hairline cracks within a 2 m radius so water cannot re-infiltrate the repaired patch.",
            "Check nearby reports on the GIS Map for clustered failures indicating sub-base fatigue.",
        ],
        "equipment_checklist": ["Vibratory plate compactor", "Bitumen tack sprayer", "Hot-mix / cold-patch asphalt", "Air compressor", "Safety cones & PPE"],
    },
    "alligator_crack": {
        "plain_summary": "Interconnected polygonal cracks caused by repeated heavy traffic loads over a weakened or saturated road sub-base.",
        "citizen_safety": [
            "Expect uneven surface grip, especially for two-wheelers during wet conditions.",
            "Flag heavy-vehicle corridors for structural load inspection.",
        ],
        "repair_steps": [
            "1. Full-Depth Assessment: Surface sealing alone will fail; mill out the damaged asphalt and inspect the aggregate base.",
            "2. Base Stabilization: Re-compact or stabilize the sub-base and address any sub-surface moisture seepage.",
            "3. Structural Patching: Lay a new binder course and wearing course compacted to design density.",
        ],
        "preventive_measures": [
            "Install or clear sub-surface edge drains to keep the roadbed dry.",
            "Evaluate axle-load restrictions or preventive overlay if multiple segments show fatigue.",
        ],
        "equipment_checklist": ["Asphalt milling machine", "Plate/drum roller", "Tack coat & HMA", "Sub-base aggregate"],
    },
    "transverse_crack": {
        "plain_summary": "Cracks running across the road width, typically caused by thermal expansion/contraction cycles or underlying joint reflection.",
        "citizen_safety": [
            "Moderate ride-bump hazard; report widening cracks before they spall into potholes.",
        ],
        "repair_steps": [
            "1. Route & Clean: Rout the crack to a clean rectangular reservoir and blow out dust with oil-free compressed air.",
            "2. Hot-Poured Sealing: Fill with rubberized elastomeric crack sealant slightly below flush to prevent tire pick-up.",
        ],
        "preventive_measures": [
            "Perform preventive crack sealing prior to rainy seasons to block moisture ingress.",
        ],
        "equipment_checklist": ["Crack router", "Air lance", "Melter-applicator kettle", "Rubberized sealant"],
    },
    "longitudinal_crack": {
        "plain_summary": "Cracks running parallel to the traffic lane, often along paving joints or wheel paths.",
        "citizen_safety": [
            "Two-wheeler riders should avoid riding directly along wide longitudinal seams.",
        ],
        "repair_steps": [
            "1. Joint Cleaning: Clean vegetation and debris with a wire brush and compressed air.",
            "2. Sealant Application: Apply hot-poured asphalt sealant or band-aid overband sealing along the seam.",
        ],
        "preventive_measures": [
            "Audit paving joint compaction quality on adjacent road stretches.",
        ],
        "equipment_checklist": ["Air compressor", "Hot-pour sealant applicator", "Overband squeegee"],
    },
    "other_deterioration": {
        "plain_summary": "Localized surface wear, raveling, or utility-cut settlement affecting pavement smoothness.",
        "citizen_safety": ["Drive cautiously over uneven patches and loose gravel."],
        "repair_steps": [
            "1. Surface Sweep: Clear loose aggregate.",
            "2. Micro-surfacing / Fog Seal: Apply thin asphaltic overlay or patch settlement to restore friction.",
        ],
        "preventive_measures": ["Monitor surface drainage and utility-trench backfill compaction."],
        "equipment_checklist": ["Mechanical sweeper", "Emulsion sprayer", "Patching mix"],
    },
}


def build_post_detection_advisory(
    detections: List[Dict[str, Any]],
    overall_severity: str,
    uncertainty_flagged: bool = False,
    image_quality: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """
    Generate clear, actionable safety measures, step-by-step repair guidelines,
    and preventive recommendations tailored to the detected road damage and severity.
    """
    sla = SEVERITY_SLA.get(overall_severity, SEVERITY_SLA["MEDIUM"])
    categories = []
    for d in detections:
        cat = d.get("damage_category")
        if cat and cat not in categories:
            categories.append(cat)

    if not categories:
        return {
            "has_damage": False,
            "headline": "No Road Damage Detected",
            "plain_summary": "The AI model did not detect potholes or cracks above the current confidence threshold.",
            "response_window": "No immediate action required",
            "priority_label": "Clear / Unconfirmed",
            "traffic_action": "If you visually see damage, try lowering the confidence threshold slider or uploading a clearer, well-lit photo.",
            "citizen_safety": ["Capture photos from a safe roadside position without stepping into active traffic."],
            "repair_steps": [],
            "preventive_measures": ["If damage is present but missed, submit a manual report for officer inspection."],
            "equipment_checklist": [],
            "uncertainty_note": None,
        }

    primary = categories[0]
    guide = CATEGORY_GUIDELINES.get(primary, CATEGORY_GUIDELINES["other_deterioration"])
    uncertainty_note = None
    if uncertainty_flagged or (image_quality and image_quality.get("is_blurry")):
        uncertainty_note = (
            "Low-confidence or blurry image detected. An Inspection Officer should verify the photo "
            "or request a sharper daylight image before dispatching heavy equipment."
        )

    return {
        "has_damage": True,
        "primary_category": primary,
        "detected_categories": categories,
        "detection_count": len(detections),
        "severity": overall_severity,
        "headline": f"{overall_severity} Severity {primary.replace('_', ' ').title()} — {sla['priority_label']}",
        "plain_summary": guide["plain_summary"],
        "response_window": sla["response_window"],
        "priority_label": sla["priority_label"],
        "traffic_action": sla["traffic_action"],
        "citizen_safety": guide["citizen_safety"],
        "repair_steps": guide["repair_steps"],
        "preventive_measures": guide["preventive_measures"],
        "equipment_checklist": guide["equipment_checklist"],
        "uncertainty_note": uncertainty_note,
    }
