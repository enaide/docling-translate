import logging
from pathlib import Path

# Import the ollama client library
import ollama

from docling_core.types.doc import ImageRefMode, TableItem, TextItem

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption

_log = logging.getLogger(__name__)

IMAGE_RESOLUTION_SCALE = 2.0


def translate(text: str, src: str = "en", dest: str = "de"):
    """
    Translates text using a local Ollama LLM (granite3-dense:latest).
    """
    _log.info(f"Translating text using Ollama with granite3-dense:latest from {src} to {dest}")
    try:
        # Construct the prompt for the LLM.
        # You can adjust this prompt to better suit the translation task
        # and the capabilities of the granite3-dense model.
        prompt = f"Translate the following {src} text to {dest}: {text}"

        # Call the Ollama model
        client = ollama.Client(host="http://127.0.0.1:11434")
        response = client.chat(model='granite3.1-dense:2b-instruct-q8_0', messages=[
            {
                'role': 'user',
                'content': prompt,
            },
        ])
        translated_text = response['message']['content']
        return translated_text
    except Exception as e:
        _log.error(f"Error during translation with Ollama: {e}")
        return text # Return original text on error


def main():
    logging.basicConfig(level=logging.INFO)

    input_doc_path = Path("./input/2206.01062v1.pdf")
    output_dir = Path("scratch")

    # Ensure the output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)

    # Important: For operating with page images, we must keep them, otherwise the DocumentConverter
    # will destroy them for cleaning up memory.
    # This is done by setting PdfPipelineOptions.images_scale, which also defines the scale of images.
    # scale=1 correspond of a standard 72 DPI image
    # The PdfPipelineOptions.generate_* are the selectors for the document elements which will be enriched
    # with the image field
    pipeline_options = PdfPipelineOptions()
    pipeline_options.images_scale = IMAGE_RESOLUTION_SCALE
    pipeline_options.generate_page_images = True
    pipeline_options.generate_picture_images = True

    doc_converter = DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
        }
    )
    _log.info(f"Converting document: {input_doc_path}")
    conv_res = doc_converter.convert(input_doc_path)
    conv_doc = conv_res.document
    doc_filename = conv_res.input.file.name # Use .name to get just the filename

    # Save markdown with embedded pictures in original text
    md_filename_orig = output_dir / f"{doc_filename}-with-images-orig.md"
    _log.info(f"Saving original markdown to: {md_filename_orig}")
    conv_doc.save_as_markdown(md_filename_orig, image_mode=ImageRefMode.EMBEDDED)

    _log.info("Starting translation of document elements...")
    for element, _level in conv_res.document.iterate_items():
        if isinstance(element, TextItem):
            element.orig = element.text
            element.text = translate(text=element.text)

        elif isinstance(element, TableItem):
            for cell in element.data.table_cells:
                if cell.text: # Ensure there's text to translate in the cell
                    cell.text = translate(text=cell.text)

    # Save markdown with embedded pictures in translated text
    md_filename_translated = output_dir / f"{doc_filename}-with-images-translated.md"
    _log.info(f"Saving translated markdown to: {md_filename_translated}")
    conv_doc.save_as_markdown(md_filename_translated, image_mode=ImageRefMode.EMBEDDED)
    _log.info("Translation and saving complete.")

if __name__ == "__main__":
    main()
