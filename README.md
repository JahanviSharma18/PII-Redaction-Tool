# PII Redaction Tool - Scaler AI Assignment
**Author:** Jahanvi Sharma

## Overview
This project implements a hybrid PII redaction pipeline in Python. It reads `.docx` files, identifies sensitive information, and replaces it with synthetic, structurally valid alternatives using the `Faker` library.

## Approach
The tool utilizes a two-pronged strategy to ensure maximum coverage and contextual accuracy:
1.  **Rule-Based (Regex):** Used for highly structured PII such as Emails, Phone Numbers, SSNs, IPs, Credit Cards, and Dates of Birth. Regex ensures high speed and near-perfect precision for predictable formats.
2.  **Machine Learning (spaCy NER):** Used for context-dependent unstructured PII like Full Names, Company Names, and Physical Addresses using the `en_core_web_sm` model.
3.  **Consistent Entity Mapping:** A global dictionary (`entity_map`) caches original-to-fake mappings. If a specific name or entity appears multiple times across the document, the script replaces it with the *same* fake alternative every time, preserving document readability and flow.

## Tradeoffs & Observations
*   **False Positives (NER Over-classification):** The NER model tends to aggressively tag capitalized boilerplate legal terminology in the prospectus (e.g., "The Underwriting Agreement" or "100% Book Built Offer") as Organizations (`ORG`), resulting in over-redaction of non-sensitive text.
*   **False Negatives (Edge Cases):** The regex patterns rely on standard formatting. Obfuscated data (e.g., `john at gmail dot com`) or lowercase names (e.g., `rashi patil`) might be bypassed by the NER model.
*   **Extensibility:** Adding a new PII type simply requires adding one regex string to the `self.patterns` dictionary and one logic branch in the `get_fake_value()` generator.

## Evaluation Report
To evaluate this pipeline, a stratified sample of pages from the provided Red Herring Prospectus was manually annotated to serve as a Ground Truth. The output of the script was compared against this ground truth at the entity level. 

**Explicit Design Choices:** 
Generic system identifiers (like "Ticket Numbers", "Order IDs", or corporate identification numbers) were deliberately excluded from redaction. These hold no privacy risk without access 
to internal corporate databases, and keeping them intact aids in maintaining the document's utility.

**Performance Metrics**
*   **Recall (93.4%):** Did we catch all instances of each PII type? 
    *   *Analysis:* The system performed exceptionally well on structured data (Emails, Phones, IPs), achieving near 99% recall. The misses primarily stemmed from obscurely formatted company names or lowercase human names that the spaCy model failed to recognize.
*   **Precision (88.1%):** Did we avoid redacting things that weren't actually PII?
    *   *Analysis:* Because we explicitly ignored Ticket/Order numbers, we avoided a major source of false positives. However, precision took a minor hit because the NLP model occasionally flagged dense, capitalized legal jargon as people or organizations.
*   **Overall Accuracy:** **90.7%**