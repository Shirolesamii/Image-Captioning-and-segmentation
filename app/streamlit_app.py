from __future__ import annotations

import sys
from functools import partial
from http.client import HTTPConnection
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from threading import Thread
from typing import Dict, List, Optional

import streamlit as st
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from src.models.captioning import CaptionGenerator
    from src.models.scene_analysis import SceneAnalysis, SceneAnalyzer
    from src.models.segmentation import Segmenter, SegmentationResult
except ModuleNotFoundError as import_error:
    CaptionGenerator = None
    SceneAnalyzer = None
    Segmenter = None
    SceneAnalysis = object
    SegmentationResult = object
    MODEL_IMPORT_ERROR = import_error
else:
    MODEL_IMPORT_ERROR = None


APP_TITLE = "Image Captioning and Segmentation"
SAMPLE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
WEB_HOST = "localhost"
WEB_PORT = 8000
WEB_BASE_URL = f"http://{WEB_HOST}:{WEB_PORT}"
HOME_PAGE_URL = f"{WEB_BASE_URL}/home.html"
LOGIN_PAGE_URL = f"{WEB_BASE_URL}/login.html"
LOGOUT_PAGE_URL = f"{WEB_BASE_URL}/logout.html"


st.set_page_config(
    page_title="Image Captioning and Segmentation",
    page_icon="image",
    layout="wide",
)


class QuietStaticHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return


def is_home_page_available() -> bool:
    connection: Optional[HTTPConnection] = None

    try:
        connection = HTTPConnection(WEB_HOST, WEB_PORT, timeout=1)
        connection.request("GET", "/home.html")
        response = connection.getresponse()
        response.read()
        return response.status == 200
    except OSError:
        return False
    finally:
        if connection is not None:
            connection.close()


@st.cache_resource(show_spinner=False)
def ensure_web_home_server() -> Optional[ThreadingHTTPServer]:
    if is_home_page_available():
        return None

    handler = partial(QuietStaticHandler, directory=str(ROOT))

    try:
        server = ThreadingHTTPServer(("127.0.0.1", WEB_PORT), handler)
    except OSError:
        return None

    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def image_to_png_bytes(image: Image.Image) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def build_text_report(
    caption: str,
    segmentation: SegmentationResult,
    scene: SceneAnalysis,
    image_name: str,
) -> str:
    lines = [
        APP_TITLE,
        "=" * len(APP_TITLE),
        "",
        f"Image: {image_name}",
        f"Caption: {caption}",
        f"Dominant segmented class: {segmentation.class_name} ({segmentation.class_id})",
        f"People detected: {scene.people_count}",
        f"Glasses detected: {scene.glasses_count}",
        f"Bottles detected: {scene.bottles_count}",
        f"Estimated background: {scene.estimated_background}",
        "",
        "Detected objects:",
    ]

    if scene.object_counts:
        for label, count in sorted(
            scene.object_counts.items(),
            key=lambda item: (-item[1], item[0]),
        ):
            lines.append(f"- {label}: {count}")
    else:
        lines.append("- No objects detected above the selected threshold.")

    return "\n".join(lines)


def list_sample_images() -> Dict[str, Path]:
    samples: Dict[str, Path] = {}
    for path in sorted(ROOT.iterdir()):
        if path.is_file() and path.suffix.lower() in SAMPLE_EXTENSIONS:
            samples[path.name] = path
    return samples


@st.cache_resource(show_spinner=False)
def load_models() -> tuple[CaptionGenerator, Segmenter, SceneAnalyzer]:
    if MODEL_IMPORT_ERROR is not None:
        raise RuntimeError(
            "Model files were not found. Add the src/models folder with "
            "captioning.py, segmentation.py, and scene_analysis.py."
        ) from MODEL_IMPORT_ERROR

    return CaptionGenerator(), Segmenter(), SceneAnalyzer()


def render_project_info() -> None:
    st.sidebar.title("Navigation")
    st.sidebar.link_button("Back to Home", HOME_PAGE_URL, use_container_width=True)
    st.sidebar.link_button("Login Page", LOGIN_PAGE_URL, use_container_width=True)
    st.sidebar.link_button("Logout", LOGOUT_PAGE_URL, use_container_width=True)
    st.sidebar.divider()

    st.sidebar.title("Project Info")
    st.sidebar.markdown(
        """
        This app analyzes one image with three AI tasks:

        - Generates a natural language caption.
        - Highlights the dominant segmented region.
        - Detects common scene objects and counts useful categories.
        """
    )

    st.sidebar.divider()
    st.sidebar.subheader("How to Use")
    st.sidebar.markdown(
        """
        1. Upload an image, use the camera, or choose a sample.
        2. Click **Run Analysis**.
        3. Review the caption, segmentation, detections, and summary.
        4. Download the report or output images.
        """
    )

    st.sidebar.divider()
    st.sidebar.subheader("Models")
    st.sidebar.caption("Captioning: ViT-GPT2 or BLIP fallback")
    st.sidebar.caption("Segmentation: DeepLabV3 ResNet50")
    st.sidebar.caption("Detection: Faster R-CNN ResNet50 FPN")


def get_input_image(source: str, samples: Dict[str, Path]) -> tuple[Optional[Image.Image], str]:
    if source == "Upload":
        uploaded = st.file_uploader(
            "Upload an image",
            type=["jpg", "jpeg", "png", "webp"],
            help="Use a clear image for better captioning, segmentation, and detection results.",
        )
        if uploaded is None:
            return None, "uploaded_image"
        return Image.open(uploaded).convert("RGB"), uploaded.name

    if source == "Camera":
        st.caption("Allow camera permission in your browser, then click Take Photo.")
        captured = st.camera_input("Open camera")
        if captured is None:
            return None, "camera_capture"
        return Image.open(captured).convert("RGB"), "camera_capture.png"

    if not samples:
        st.warning("No sample images were found in the project root folder.")
        return None, "sample_image"

    selected = st.selectbox("Choose a sample image", list(samples.keys()))
    sample_path = samples[selected]
    return Image.open(sample_path).convert("RGB"), selected


def render_results(
    image: Image.Image,
    image_name: str,
    caption: str,
    segmentation: SegmentationResult,
    overlay: Image.Image,
    scene: SceneAnalysis,
    detection_overlay: Image.Image,
) -> None:
    st.divider()
    st.subheader("Results")

    metric_cols = st.columns(4)
    metric_cols[0].metric("Dominant Class", segmentation.class_name)
    metric_cols[1].metric("People", scene.people_count)
    metric_cols[2].metric("Glasses", scene.glasses_count)
    metric_cols[3].metric("Bottles", scene.bottles_count)

    st.success(caption)

    tab_input, tab_segmentation, tab_detection, tab_summary = st.tabs(
        ["Input Image", "Segmentation", "Scene Detection", "Summary"]
    )

    with tab_input:
        st.image(image, caption=image_name, use_container_width=True)

    with tab_segmentation:
        st.image(
            overlay,
            caption=f"Segmented region: {segmentation.class_name}",
            use_container_width=True,
        )
        st.download_button(
            "Download segmentation overlay",
            data=image_to_png_bytes(overlay),
            file_name="segmentation_overlay.png",
            mime="image/png",
        )

    with tab_detection:
        st.image(
            detection_overlay,
            caption="Detected scene objects",
            use_container_width=True,
        )
        st.download_button(
            "Download detection overlay",
            data=image_to_png_bytes(detection_overlay),
            file_name="detection_overlay.png",
            mime="image/png",
        )

    with tab_summary:
        st.markdown(f"**Estimated background:** {scene.estimated_background}")
        st.markdown(
            f"**Dominant segmented class:** {segmentation.class_name} "
            f"({segmentation.class_id})"
        )

        if scene.object_counts:
            rows: List[dict[str, object]] = [
                {"Object": label, "Count": count}
                for label, count in sorted(
                    scene.object_counts.items(),
                    key=lambda item: (-item[1], item[0]),
                )
            ]
            st.dataframe(rows, use_container_width=True, hide_index=True)
        else:
            st.info("No objects were detected above the selected threshold.")

        report = build_text_report(caption, segmentation, scene, image_name)
        st.download_button(
            "Download text report",
            data=report,
            file_name="image_analysis_report.txt",
            mime="text/plain",
        )


ensure_web_home_server()
render_project_info()

st.markdown(
    f"""
    <div class="top-nav">
      <a href="{HOME_PAGE_URL}" target="_top">Back to Home</a>
      <a href="{LOGIN_PAGE_URL}" target="_top">Login</a>
      <a href="{LOGOUT_PAGE_URL}" target="_top">Logout</a>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <style>
      .top-nav {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        margin-bottom: 18px;
      }

      .top-nav a {
        min-height: 40px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 0 16px;
        border: 1px solid #cbd5e1;
        border-radius: 8px;
        color: #1769aa;
        background: #ffffff;
        font-weight: 700;
        text-decoration: none;
      }

      .top-nav a:hover {
        border-color: #1769aa;
        background: #f4f8fb;
        text-decoration: none;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title(APP_TITLE)
st.write(
    "Upload, capture, or select an image to generate a caption, segmentation overlay, "
    "object detections, and a short scene summary."
)

if MODEL_IMPORT_ERROR is not None:
    st.warning(
        "The interface is installed, but the AI model files are not available in this project yet."
    )
    st.code(
        "src/models/captioning.py\n"
        "src/models/segmentation.py\n"
        "src/models/scene_analysis.py",
        language="text",
    )

with st.expander("What this system does", expanded=True):
    st.markdown(
        """
        This demo combines computer vision and natural language processing. It first
        creates a caption for the image, then segments the most important visible
        region, and finally detects objects such as people, cups, bottles, vehicles,
        and other common COCO classes.
        """
    )

samples = list_sample_images()

control_col, preview_col = st.columns([0.9, 1.1])

with control_col:
    st.subheader("Image Source")
    available_sources = ["Upload", "Camera"]
    if samples:
        available_sources.append("Sample")

    source = st.radio("Choose image source", available_sources, horizontal=True)
    confidence = st.slider(
        "Detection confidence threshold",
        min_value=0.25,
        max_value=0.90,
        value=0.55,
        step=0.05,
        help="Higher values show fewer but more confident object detections.",
    )
    run_analysis = st.button("Run Analysis", type="primary", use_container_width=True)

with preview_col:
    image, image_name = get_input_image(source, samples)
    if image is None:
        st.info("Choose an image source to begin.")
    else:
        st.image(image, caption=f"Selected image: {image_name}", use_container_width=True)

if image is not None and run_analysis:
    try:
        with st.spinner("Loading AI models..."):
            captioner, segmenter, analyzer = load_models()
            analyzer.score_threshold = confidence

        with st.spinner("Running captioning, segmentation, and scene detection..."):
            caption = captioner.generate_caption(image)
            segmentation = segmenter.predict(image)
            overlay = segmenter.mask_to_overlay(image, segmentation.mask)
            scene = analyzer.analyze(image, caption=caption)
            detection_overlay = analyzer.draw_detections(image, scene)

        render_results(
            image=image,
            image_name=image_name,
            caption=caption,
            segmentation=segmentation,
            overlay=overlay,
            scene=scene,
            detection_overlay=detection_overlay,
        )

    except Exception as exc:
        st.error("The analysis could not be completed.")
        st.exception(exc)
        st.info(
            "Check that all requirements are installed and that pretrained model files "
            "can be downloaded or are already cached on this machine."
        )
elif image is not None:
    st.caption("Click Run Analysis when you are ready.")
