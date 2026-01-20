import re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import os

def create_docx(md_file, output_file):
    doc = Document()
    
    # Set default style
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Arial'
    font.size = Pt(11)

    with open(md_file, 'r') as f:
        lines = f.readlines()

    table_mode = False
    table_lines = []
    
    code_block_mode = False

    for line in lines:
        line = line.rstrip()
        
        # Handle Code Blocks
        if line.startswith('```'):
            code_block_mode = not code_block_mode
            continue
        
        if code_block_mode:
            p = doc.add_paragraph(line)
            p.style = 'Quote' # Use Quote style for code for now
            continue

        # Handle Tables
        if line.strip().startswith('|'):
            table_mode = True
            table_lines.append(line)
            continue
        elif table_mode:
            # End of table
            table_mode = False
            process_table(doc, table_lines)
            table_lines = []
            if not line.strip():
                continue

        # Handle Headers
        if line.startswith('# '):
            doc.add_heading(line[2:], level=1)
        elif line.startswith('## '):
            doc.add_heading(line[3:], level=2)
        elif line.startswith('### '):
            doc.add_heading(line[4:], level=3)
        elif line.startswith('#### '):
            doc.add_heading(line[5:], level=4)
        
        # Handle Images
        elif line.startswith('![') and '](' in line:
            # Extract path
            match = re.search(r'\((.*?)\)', line)
            if match:
                img_path = match.group(1)
                caption = line[2:line.find(']')]
                if os.path.exists(img_path):
                    try:
                        doc.add_picture(img_path, width=Inches(6))
                        # Center the image
                        last_paragraph = doc.paragraphs[-1]
                        last_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        
                        # Add caption
                        # cap = doc.add_paragraph(caption)
                        # cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        # cap.style = 'Caption'
                    except Exception as e:
                        doc.add_paragraph(f"[Image: {img_path} - Error: {str(e)}]")
                else:
                    doc.add_paragraph(f"[Image not found: {img_path}]")
        
        # Handle Blockquotes
        elif line.startswith('> '):
            p = doc.add_paragraph(line[2:])
            p.style = 'Quote'
            
        # Handle Lists
        elif line.strip().startswith('- '):
            p = doc.add_paragraph(line.strip()[2:], style='List Bullet')
            
        elif line.strip().startswith('1. '): # specific to numbered list "1." for now
             p = doc.add_paragraph(line.strip()[3:], style='List Number')
             
        # Handle Horizontal Rules
        elif line.strip() == '---':
            doc.add_page_break()
            
        # Normal Text
        elif line.strip():
            # Basic bold formatting **text**
            parts = re.split(r'(\*\*.*?\*\*)', line)
            p = doc.add_paragraph()
            for part in parts:
                if part.startswith('**') and part.endswith('**'):
                    run = p.add_run(part[2:-2])
                    run.bold = True
                else:
                    p.add_run(part)

    doc.save(output_file)
    print(f"Document saved to {output_file}")

def process_table(doc, lines):
    # Filter out the separator line |---|---|
    content_lines = [l for l in lines if set(l.strip()) != {'|', '-', ' '}]
    
    if not content_lines:
        return

    # Determine columns from first line
    headers = [c.strip() for c in content_lines[0].strip('|').split('|')]
    cols = len(headers)
    
    table = doc.add_table(rows=0, cols=cols)
    table.style = 'Table Grid'
    
    # Header row
    hdr_cells = table.add_row().cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = h
        run = hdr_cells[i].paragraphs[0].runs[0]
        run.bold = True
        
    # Data rows
    for line in content_lines[1:]:
        # Skip separator lines if any sneaked in
        if '---' in line: continue
            
        row_cells = table.add_row().cells
        data = [c.strip() for c in line.strip('|').split('|')]
        for i, d in enumerate(data):
            if i < cols:
                row_cells[i].text = d

if __name__ == '__main__':
    create_docx('technical_specification.md', 'Novitas_Technical_Specification.docx')
