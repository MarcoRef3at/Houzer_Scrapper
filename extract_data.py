import fitz  # PyMuPDF
import json
import os
import re
from PIL import Image
import io

def extract_pdf_data(pdf_path):
    if not os.path.exists("images"):
        os.makedirs("images")

    doc = fitz.open(pdf_path)
    data = []

    full_text = ""
    for page in doc:
        full_text += page.get_text()

    # Regex to find product name followed by price.
    # Name should not be a number.
    product_pattern = re.compile(r'^(?![\d,]+$)(.+)$' + '\n' + r'^([\d,]+)$', re.MULTILINE)

    products_found = []
    last_pos = 0
    for match in product_pattern.finditer(full_text):
        name = match.group(1).strip()
        price_str = match.group(2).strip().replace(',', '')

        # Skip if name is too long (likely a description line) or empty
        if len(name) > 100 or not name:
            continue

        price = int(price_str)

        # Description is the text between the price and the next product name
        start_of_desc = match.end()
        next_match = product_pattern.search(full_text, start_of_desc)
        end_of_desc = next_match.start() if next_match else len(full_text)

        description = full_text[start_of_desc:end_of_desc].strip()

        # Clean up description
        description = re.sub(r'^\s*-\s*', '', description, flags=re.MULTILINE)
        description = description.replace('\n', ' ').strip()


        products_found.append({
            "name": name,
            "price": price,
            "description": description,
            "code": None,
            "image": None
        })

    data = products_found

    # Image extraction
    img_counter = 0
    for i in range(len(doc)):
        page = doc[i]
        image_list = page.get_images(full=True)
        for img_index, img in enumerate(image_list):
            xref = img[0]
            base_image = doc.extract_image(xref)
            image_bytes = base_image["image"]
            image_ext = base_image["ext"]
            image_filename = f"images/{os.path.splitext(os.path.basename(pdf_path))[0].strip()}_page{i+1}_{img_counter}.{image_ext}"
            with open(image_filename, "wb") as f:
                f.write(image_bytes)
            img_counter += 1
            # Image association is too unreliable, so I'm skipping it for now.

    # Code extraction
    codes = re.findall(r'^\d{4}$', full_text, re.MULTILINE)

    # Assign codes sequentially
    for i in range(min(len(data), len(codes))):
        data[i]['code'] = codes[i]

    return data

def main():
    """
    Main function to process all PDF files in the current directory.
    """
    pdf_files = [f for f in os.listdir('.') if f.lower().endswith('.pdf')]

    for pdf_file in pdf_files:
        print(f"Processing {pdf_file}...")
        try:
            extracted_data = extract_pdf_data(pdf_file)

            json_filename = os.path.splitext(pdf_file)[0].strip().replace(' ', '_') + ".json"
            with open(json_filename, 'w', encoding='utf-8') as f:
                json.dump(extracted_data, f, indent=4, ensure_ascii=False)

            print(f"Data extracted to {json_filename}")
        except Exception as e:
            print(f"Could not process {pdf_file}: {e}")

if __name__ == "__main__":
    main()
