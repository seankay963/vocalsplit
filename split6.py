from flask import Flask, render_template, request, send_from_directory, redirect, url_for
import os
import subprocess
import uuid
import sys
import shutil

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
OUTPUT_BASE = "separated_stems"
OUTPUT_FOLDER = os.path.join(OUTPUT_BASE, "htdemucs")

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)


def separate_audio(input_path):
    command = [
        sys.executable, "-m", "demucs.separate",
        "-n", "htdemucs",
        "--out", OUTPUT_BASE,
        input_path
    ]
    subprocess.run(command, check=True)

    base_name = os.path.splitext(os.path.basename(input_path))[0]

    for folder in os.listdir(OUTPUT_FOLDER):
        if base_name in folder:
            return os.path.join(OUTPUT_FOLDER, folder)

    return None


def get_library():
    library = []
    if not os.path.exists(OUTPUT_FOLDER):
        return library

    for folder in sorted(os.listdir(OUTPUT_FOLDER), reverse=True):
        folder_path = os.path.join(OUTPUT_FOLDER, folder)
        if os.path.isdir(folder_path):
            stems = [f for f in os.listdir(folder_path) if f.endswith(".wav")]
            library.append({
                "name": folder,
                "path": folder_path.replace("\\", "/"),
                "stems": stems
            })
    return library


@app.route("/", methods=["GET", "POST"])
def index():
    files = None
    current_folder = None
    error = None

    if request.method == "POST":
        file = request.files.get("audio")
        if not file or file.filename == "":
            error = "Please select an audio file"
        else:
            unique_name = f"{uuid.uuid4()}_{file.filename}"
            input_path = os.path.join(UPLOAD_FOLDER, unique_name)
            file.save(input_path)

            try:
                output_path = separate_audio(input_path)

                # 🔥 DELETE uploaded file after split
                if os.path.exists(input_path):
                    os.remove(input_path)

                if output_path:
                    files = os.listdir(output_path)
                    current_folder = output_path.replace("\\", "/")

            except Exception as e:
                error = str(e)

    library = get_library()

    return render_template(
        "split6.html",
        files=files,
        folder=current_folder,
        library=library,
        error=error
    )


@app.route("/download/<path:folder>/<filename>")
def download_file(folder, filename):
    return send_from_directory(folder, filename, as_attachment=True)


@app.route("/delete/<folder>", methods=["POST"])
def delete_folder(folder):
    folder_path = os.path.join(OUTPUT_FOLDER, folder)

    if os.path.exists(folder_path):
        shutil.rmtree(folder_path)

    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)