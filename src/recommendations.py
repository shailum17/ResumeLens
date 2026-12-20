"""Transparent suggestions based only on the evidence in this comparison."""


def suggest_revisions(health, required, preferred, keywords):
    tips = []
    sections = health["sections"]
    if "Contact" not in sections:
        tips.append(("Check your contact details", "Make sure an email address or phone number appears in the extracted text."))
    if required["missing"]:
        names = ", ".join(required["missing"][:5])
        tips.append(("Check required skills first", f"Look for other names for {names}. If you have used them, describe the work and your contribution. Treat genuine gaps as learning goals."))
    listed = [s for s in required["matched"] + preferred["matched"]
              if set(health["evidence"][s]) == {"Skills"}]
    if listed:
        names = ", ".join(listed[:4])
        tips.append(("Show where you used a listed skill", f"{names} appears only in the skills list. Add a project or experience bullet describing what you did with {listed[0]} and what changed."))
    if health["generic"] or ("Experience" in sections and not health["verbs"]):
        tips.append(("Make experience bullets specific", "Start with a verb such as Built or Improved. Describe your contribution and include a verified outcome if available."))
    if "Projects" not in sections or "Profile links" not in sections:
        tips.append(("Make your work easy to verify", "Include a relevant project and a public link to your work. Check that the reviewer can open it."))
    if "Summary" not in sections:
        tips.append(("Consider a short summary", "Highlight a relevant contribution and the part of the role it prepares you for."))
    if health["repeated"]:
        word = next(iter(health["repeated"]))
        tips.append(("Check repeated wording", f"Review the repeated term “{word}”. Replace unnecessary mentions with examples of your work."))
    if keywords["missing"]:
        names = ", ".join(keywords["missing"][:3])
        tips.append(("Review the posting’s language", f"Check whether {names} describe your work. Use the posting’s wording only where it accurately conveys your experience."))
    if preferred["missing"]:
        names = ", ".join(preferred["missing"][:4])
        tips.append(("Consider preferred skills", f"The posting also mentions {names}. Include a relevant example if you have one. These skills carry less weight."))
    return tips or [("Verify your examples", "Check each contribution against the posting and confirm that any figures are accurate.")]
