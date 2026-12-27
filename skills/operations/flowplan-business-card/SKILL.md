---
name: flowplan-business-card
description: Use when saving business card photos to Flowplan.
metadata:
  version: "1.1.0"
  author: Dust Wave
  hermes:
    tags: [flowplan, contacts, business-card, photos]
    related_skills: [flowplan-workspace]
---

# Business cards to Point People

Load the sibling `flowplan-workspace` skill first and follow **Personal intake** with kind `contact`. Capture requests include a photo of a card sent directly to this skill. A request to transcribe, identify, or preview alone does not authorize a save.

## Read the photographs

- Read every inline photo, including fronts, backs, crops and alternate angles. A legible chat image is sufficient without a file path. Group by printed identity and combine complementary sides. Process distinct people separately and sequentially. A generic company reverse belongs with a front only when the pairing is clear. Ask if names or pairing are uncertain.
- Transcribe names with accents, organization, direct and alternate email, labeled phone and extension, address, city, website, title, department, specialties and social or portfolio handles. Recheck small print and ambiguous digits against the other images. Prefer a direct phone over a switchboard. Preserve international prefixes. Do not invent facts, browse for a person, open QR destinations, or send images to another OCR service.
- Save only the extracted data. Never attach the photographs. Keep a printed title, extra numbers, fax, additional contact channels and unmatched location or role in concise plain-text details. Avoid repeating structured fields. Use an exact current Location and one or more supported Role choices only when the card supports them. Use a full HTTP(S) address for a printed website. Leave unrelated fields alone.
- A full name and at least one nonempty matching email (either slot), phone, organization, address or website are required for an automatic update. A name alone, a city or a broad role cannot identify someone. Check conflicting evidence, particularly shared company numbers. A new card needs a legible name and some useful detail.

## Example input

~~~json
{
  "fields": {
    "name": "Avery Chen",
    "organization": "Mesa Pictures",
    "email": "avery@mesa.example",
    "email2": "production@mesa.example",
    "phone": "+1 505 555 0100",
    "address": "12 Example Street, Santa Fe, NM 87501",
    "location": "Santa Fe",
    "website": "https://mesa.example",
    "roles": ["Director"]
  },
  "details": "Creative Director, Documentary Unit. Office extension 42."
}
~~~

For a batch, report created, updated, unchanged and unresolved contacts separately with their links. Never treat a contact as approval to invite or subscribe someone.
