# docling-translate

Traducción de un PDF al alemán preservando su estructura, elemento a elemento: Docling convierte a Markdown
con imágenes embebidas y un LLM local (Ollama) traduce cada párrafo y cada celda de tabla.

Laboratorio, 07/2025. Sin licencia declarada.

---

## 1. Qué hace

1. Convierte `input/2206.01062v1.pdf` (el informe técnico de Docling) a Markdown con imágenes embebidas.
2. Recorre el documento por elementos:
   - `TextItem` → guarda el texto original en `element.orig` y traduce `element.text`.
   - `TableItem` → traduce cada celda con texto.
3. Escribe dos ficheros en `scratch/`:
   - `2206.01062v1.pdf-with-images-orig.md` (original)
   - `2206.01062v1.pdf-with-images-translated.md` (traducido)

Idiomas: origen `en`, destino `de` (parámetros por defecto de `translate()`).

## 2. Stack

| Pieza | Valor |
|---|---|
| Conversión | `docling`, `docling-core` (`DocumentConverter`, `PdfPipelineOptions`, `PdfFormatOption`) |
| Escala de imágenes | `IMAGE_RESOLUTION_SCALE = 2.0`, con `generate_page_images` y `generate_picture_images` |
| Traducción | `ollama` contra `http://127.0.0.1:11434` |
| Modelo | `granite3.1-dense:2b-instruct-q8_0` |
| Salida | `save_as_markdown(..., image_mode=ImageRefMode.EMBEDDED)` |
| Python | 3.10.18 (`.python-version`) |

**Nota de reproducibilidad**: el `pyproject.toml` declara `dependencies = []` y el `uv.lock` solo contiene el
proyecto. Las dependencias reales son:

```bash
pip install docling docling-core ollama
```

Pendiente declararlas (ver §5).

## 3. Puesta en marcha

```bash
# 1. Servidor de inferencia local con el modelo
ollama pull granite3.1-dense:2b-instruct-q8_0
ollama serve

# 2. Dependencias
python3.10 -m venv .venv && source .venv/bin/activate
pip install docling docling-core ollama

# 3. Ejecución (desde la raíz del proyecto: las rutas son relativas)
python main.py
```

Rutas codificadas en `main()`: entrada `./input/2206.01062v1.pdf`, salida `scratch/`.

## 4. Decisiones de diseño

- **Traducir elementos, no texto plano**: al recorrer `iterate_items()` y traducir `TextItem` y las celdas de
  `TableItem` por separado, se conservan la estructura del documento, las referencias a figuras y el orden de
  las tablas. Traducir el Markdown completo habría roto la sintaxis.
- **Guardar el original**: `element.orig` conserva el texto de partida, lo que permite comparar ambos
  Markdown sin volver a convertir el PDF.
- **Imágenes embebidas en ambos ficheros**: las dos salidas son autocontenidas, sin dependencias de una
  carpeta de imágenes aparte.

## 5. Limitaciones

- **Dependencias no declaradas**: `pyproject.toml` vacío y `uv.lock` sin paquetes.
- **Sin lotes**: una llamada al modelo por elemento, en serie. Un documento largo tarda y no hay concurrencia,
  reintentos ni caché.
- **Fallo silencioso**: el `except` de `translate()` registra el error y devuelve el texto original, de modo que
  un fallo del modelo produce un Markdown mezclado sin avisar en la salida.
- **Rutas y modelo fijos** en el código (`./input/...`, `scratch/`, `granite3.1-dense`).
- Sin pruebas automatizadas ni integración continua.

## 6. Estructura

```
.
├── main.py                 conversión + traducción + escritura
├── input/
│   └── 2206.01062v1.pdf    documento de entrada
├── scratch/                salidas: original y traducida
├── pyproject.toml          dependencias (vacías)
└── uv.lock
```

## 7. Trabajo pendiente

1. Declarar `docling`, `docling-core` y `ollama` en `pyproject.toml`, y regenerar el lock.
2. Parametrizar entrada, salida, idiomas y modelo por argumentos o variables de entorno.
3. Traducir en lotes con reintentos y control de errores explícito (no devolver el original en silencio).
4. Añadir una comprobación de que el número de elementos traducidos coincide con el de originales.
