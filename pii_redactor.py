import re
import spacy
import pytesseract
import cv2
from faker import Faker
from docx import Document
from PIL import Image

class PIIRedactor:
    def __init__(self):
        # Initialize Faker and SpaCy NLP model
        self.fake = Faker('en_IN') # Localized to India for contextual accuracy
        self.nlp = spacy.load("en_core_web_sm")
        
        # Consistent Entity Mapping: Ensure 'Rashi Patil' always becomes 'John Doe'
        self.entity_map = {}
        
        # Regex patterns for structured PII
        # Extensibility: Add new keys and regex patterns here to expand detection
        self.patterns = {
            'EMAIL': r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
            'PHONE': r'(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
            'SSN': r'\b\d{3}-\d{2}-\d{4}\b',
            'CREDIT_CARD': r'\b(?:\d[ -]*?){13,16}\b',
            'IP_ADDRESS': r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b',
            'DOB': r'\b\d{2}[-/]\d{2}[-/]\d{4}\b',
            'AADHAAR': r'\b\d{4}\s\d{4}\s\d{4}\b',
            'PAN': r'\b[A-Z]{5}[0-9]{4}[A-Z]\b'
        }

    def get_fake_value(self, entity_type, original_text):
        """Retrieves or generates a consistent synthetic alternative for PII."""
        if original_text in self.entity_map:
            return self.entity_map[original_text]
            
        if entity_type == 'PERSON':
            fake_val = self.fake.name()
        elif entity_type == 'ORG':
            fake_val = self.fake.company()
        elif entity_type == 'GPE' or entity_type == 'FAC':
            fake_val = self.fake.address().replace('\n', ', ')
        elif entity_type == 'EMAIL':
            fake_val = self.fake.email()
        elif entity_type == 'PHONE':
            fake_val = self.fake.phone_number()
        elif entity_type == 'SSN':
            fake_val = self.fake.ssn()
        elif entity_type == 'CREDIT_CARD':
            fake_val = self.fake.credit_card_number()
        elif entity_type == 'IP_ADDRESS':
            fake_val = self.fake.ipv4()
        elif entity_type == 'DOB':
            fake_val = self.fake.date_of_birth().strftime("%d/%m/%Y")
        elif entity_type == 'AADHAAR':
            fake_val = f"{self.fake.random_number(digits=4, fix_len=True)} {self.fake.random_number(digits=4, fix_len=True)} {self.fake.random_number(digits=4, fix_len=True)}"
        elif entity_type == 'PAN':
            fake_val = f"ABCDE{self.fake.random_number(digits=4, fix_len=True)}F"
        else:
            fake_val = "[REDACTED]"
            
        self.entity_map[original_text] = fake_val
        return fake_val

    def redact_text(self, text):
        """Core redaction logic combining Regex and NER."""
        if not text.strip():
            return text
            
        redacted_text = text
        
        # Step 1: Regex for structured data
        for entity_type, pattern in self.patterns.items():
            matches = re.finditer(pattern, redacted_text)
            for match in matches:
                original = match.group()
                fake_val = self.get_fake_value(entity_type, original)
                redacted_text = redacted_text.replace(original, fake_val)
                
        # Step 2: NER for unstructured data (Names, Companies, Addresses)
        doc = self.nlp(redacted_text)
        
        # Iterate backwards to avoid index shifting when replacing substrings
        for ent in reversed(doc.ents):
            if ent.label_ in ['PERSON', 'ORG', 'GPE', 'FAC']:
                original = ent.text
                fake_val = self.get_fake_value(ent.label_, original)
                redacted_text = redacted_text[:ent.start_char] + fake_val + redacted_text[ent.end_char:]
                
        return redacted_text

    def process_docx(self, input_path, output_path):
        """Parses and redacts a Microsoft Word document."""
        doc = Document(input_path)
        
        for para in doc.paragraphs:
            para.text = self.redact_text(para.text)
                
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    cell.text = self.redact_text(cell.text)
                        
        doc.save(output_path)
        print(f"[+] Document redacted successfully: {output_path}")

    def process_image(self, image_path, output_text_path):
        """Extracts text from an image using OCR and redacts it."""
        # Pre-process image for better OCR accuracy
        image = cv2.imread(image_path)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
        
        # Extract text
        extracted_text = pytesseract.image_to_string(gray)
        
        # Redact text
        redacted_text = self.redact_text(extracted_text)
        
        with open(output_text_path, 'w', encoding='utf-8') as f:
            f.write(redacted_text)
        print(f"[+] Image OCR text redacted successfully: {output_text_path}")


if __name__ == "__main__":
    redactor = PIIRedactor()
    
    # Redact the Prospectus
    # Ensure 'Red Herring Prospectus.docx' is in the same directory
    redactor.process_docx('Red Herring Prospectus.docx', 'Redacted_Red_Herring_Prospectus.docx')
    
    # Redact ID Cards (Assuming images are named pan_card.jpg and aadhaar_card.jpg)
    # redactor.process_image('pan_card.jpg', 'Redacted_PAN.txt')
    # redactor.process_image('aadhaar_card.jpg', 'Redacted_Aadhaar.txt')