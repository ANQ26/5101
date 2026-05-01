import os
from abc import ABC, abstractmethod
from typing import Optional

class BaseParser(ABC):
    @abstractmethod
    def parse(self, file_path: str) -> str:
        pass

class PDFParser(BaseParser):
    def parse(self, file_path: str) -> str:
        from pypdf import PdfReader
        text = ""
        try:
            reader = PdfReader(file_path)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n\n"
        except Exception as e:
            raise RuntimeError(f"Failed to parse PDF: {str(e)}")
        return text.strip()

class DocxParser(BaseParser):
    def parse(self, file_path: str) -> str:
        from docx import Document
        text = ""
        try:
            doc = Document(file_path)
            for para in doc.paragraphs:
                if para.text.strip():
                    text += para.text + "\n"
            
            for table in doc.tables:
                text += "\n[TABLE]\n"
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells)
                    if row_text.strip():
                        text += row_text + "\n"
        except Exception as e:
            raise RuntimeError(f"Failed to parse DOCX: {str(e)}")
        return text.strip()

class TxtParser(BaseParser):
    def parse(self, file_path: str) -> str:
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read().strip()
        except Exception as e:
            raise RuntimeError(f"Failed to parse TXT: {str(e)}")

class MarkdownParser(BaseParser):
    def parse(self, file_path: str) -> str:
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read().strip()
        except Exception as e:
            raise RuntimeError(f"Failed to parse Markdown: {str(e)}")

class PptxParser(BaseParser):
    def parse(self, file_path: str) -> str:
        from pptx import Presentation
        text = ""
        try:
            prs = Presentation(file_path)
            for slide_num, slide in enumerate(prs.slides, 1):
                text += f"\n[Slide {slide_num}]\n"
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        text += shape.text.strip() + "\n"
        except Exception as e:
            raise RuntimeError(f"Failed to parse PPTX: {str(e)}")
        return text.strip()

class XlsxParser(BaseParser):
    def parse(self, file_path: str) -> str:
        from openpyxl import load_workbook
        text = ""
        try:
            wb = load_workbook(file_path, data_only=True)
            for sheet_name in wb.sheetnames:
                text += f"\n[Sheet: {sheet_name}]\n"
                ws = wb[sheet_name]
                for row in ws.iter_rows(values_only=True):
                    row_text = " | ".join(str(cell) if cell is not None else "" for cell in row)
                    if row_text.strip():
                        text += row_text + "\n"
        except Exception as e:
            raise RuntimeError(f"Failed to parse XLSX: {str(e)}")
        return text.strip()

class DocumentParser:
    def __init__(self):
        self.parsers = {
            'pdf': PDFParser(),
            'docx': DocxParser(),
            'doc': DocxParser(),
            'txt': TxtParser(),
            'md': MarkdownParser(),
            'pptx': PptxParser(),
            'ppt': PptxParser(),
            'xlsx': XlsxParser(),
            'xls': XlsxParser(),
        }

    def parse(self, file_path: str, file_type: Optional[str] = None) -> str:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        if file_type is None:
            file_type = os.path.splitext(file_path)[1][1:].lower()

        parser = self.parsers.get(file_type.lower())
        if parser is None:
            raise ValueError(f"Unsupported file type: {file_type}")

        return parser.parse(file_path)
