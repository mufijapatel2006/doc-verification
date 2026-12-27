import unittest
from ocr.aadhaar_parser import validate_verhoeff, parse_aadhaar_document, mask_aadhaar
from ocr.pan_parser import parse_pan_document, mask_pan

class TestOCRAndParsers(unittest.TestCase):

    def test_verhoeff_algorithm(self):
        # 234567890124 is mathematically valid with Verhoeff
        self.assertTrue(validate_verhoeff("234567890124"))
        # Changing one digit should immediately fail Verhoeff checksum
        self.assertFalse(validate_verhoeff("234567890129"))
        self.assertFalse(validate_verhoeff("123456789012"))

    def test_aadhaar_parsing_and_masking(self):
        sample_text = """
        GOVERNMENT OF INDIA
        ARUN KUMAR SHARMA
        DOB: 15/08/1990
        Male
        2345 6789 0124
        Help: 1947
        """
        parsed = parse_aadhaar_document(sample_text)
        self.assertTrue(parsed['identifier_found'])
        self.assertEqual(parsed['masked_identifier'], "XXXX XXXX 0124")
        self.assertTrue(parsed['is_format_valid'])
        self.assertTrue(parsed['verhoeff_checksum_valid'])
        self.assertEqual(parsed['dob'], "15/08/1990")
        self.assertEqual(parsed['gender'], "Male")

    def test_pan_parsing_and_masking(self):
        sample_text = """
        INCOME TAX DEPARTMENT
        GOVT OF INDIA
        RAJESH KUMAR VERMA
        SURESH VERMA
        10/05/1985
        ABCDE1234F
        """
        parsed = parse_pan_document(sample_text)
        self.assertTrue(parsed['identifier_found'])
        self.assertEqual(parsed['masked_identifier'], "ABCDE****F")
        self.assertTrue(parsed['is_format_valid'])
        self.assertEqual(parsed['entity_code'], 'D') # 4th letter is 'D' (not in standard P,C,H)
        
        # Test individual PAN with 'P' and matching surname 'V'
        sample_text_p = """
        INCOME TAX DEPARTMENT
        GOVT OF INDIA
        RAJESH KUMAR VERMA
        SURESH VERMA
        10/05/1985
        ABCPV1234F
        """
        parsed_p = parse_pan_document(sample_text_p)
        self.assertEqual(parsed_p['entity_code'], 'P')
        self.assertEqual(parsed_p['entity_type'], 'Individual (Person)')
        self.assertTrue(parsed_p['surname_rule_matched'])

    def test_masking_helpers(self):
        self.assertEqual(mask_pan("BNZPK4921M"), "BNZPK****M")
        self.assertEqual(mask_aadhaar("987654321098"), "XXXX XXXX 1098")

if __name__ == '__main__':
    unittest.main()
