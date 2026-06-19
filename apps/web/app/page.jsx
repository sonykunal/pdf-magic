"use client";

import {
  ArrowDownToLine,
  Combine,
  FileArchive,
  FileImage,
  FileText,
  Loader2,
  RotateCw,
  Scissors,
  ServerCog,
  Sparkles,
  UploadCloud
} from "lucide-react";
import { useMemo, useRef, useState } from "react";

const tools = [
  {
    id: "images",
    label: "Images to PDF",
    icon: FileImage,
    summary: "Upload JPG or PNG images and receive a single polished PDF.",
    endpoint: "/server/convert/images-to-pdf",
    output: "images.pdf"
  },
  {
    id: "merge",
    label: "Merge PDFs",
    icon: Combine,
    summary: "Send multiple PDFs to Python and combine them in your selected order.",
    endpoint: "/server/convert/merge",
    output: "merged.pdf"
  },
  {
    id: "split",
    label: "Split PDF",
    icon: Scissors,
    summary: "Extract a clean page range from one PDF on the backend.",
    endpoint: "/server/convert/split",
    output: "selected-pages.pdf"
  },
  {
    id: "rotate",
    label: "Rotate PDF",
    icon: RotateCw,
    summary: "Rotate every page using server-side PDF processing.",
    endpoint: "/server/convert/rotate",
    output: "rotated.pdf"
  },
  {
    id: "watermark",
    label: "Watermark",
    icon: Sparkles,
    summary: "Apply watermark text across every page in Python.",
    endpoint: "/server/convert/watermark",
    output: "watermarked.pdf"
  },
  {
    id: "docx",
    label: "PDF to DOCX",
    icon: FileText,
    summary: "Use layout-aware Python conversion for editable Word files.",
    endpoint: "/server/convert/pdf-to-docx",
    output: "converted.docx"
  }
];

const accepts = {
  images: "image/png,image/jpeg",
  merge: "application/pdf",
  split: "application/pdf",
  rotate: "application/pdf",
  watermark: "application/pdf",
  docx: "application/pdf"
};

export default function Home() {
  const [activeTool, setActiveTool] = useState("images");
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("Choose files to begin.");
  const [range, setRange] = useState({ start: "1", end: "1" });
  const [rotation, setRotation] = useState("90");
  const [watermark, setWatermark] = useState("Confidential");
  const inputRef = useRef(null);

  const currentTool = useMemo(
    () => tools.find((tool) => tool.id === activeTool),
    [activeTool]
  );

  const fileList = files.length
    ? files.map((file) => file.name).join(", ")
    : "No files selected";

  function chooseTool(toolId) {
    setActiveTool(toolId);
    setFiles([]);
    setMessage("Choose files to begin.");
    if (inputRef.current) {
      inputRef.current.value = "";
    }
  }

  function onFilesSelected(event) {
    const selected = Array.from(event.target.files || []);
    setFiles(selected);
    setMessage(
      selected.length
        ? `${selected.length} file${selected.length === 1 ? "" : "s"} ready for backend processing.`
        : "Choose files to begin."
    );
  }

  function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  function requireFiles() {
    if (activeTool === "images" && files.length < 1) {
      throw new Error("Add at least one JPG or PNG image.");
    }
    if (activeTool === "merge" && files.length < 2) {
      throw new Error("Add at least two PDF files.");
    }
    if (!["images", "merge"].includes(activeTool) && !files[0]) {
      throw new Error("Add one PDF file.");
    }
    if (activeTool === "watermark" && !watermark.trim()) {
      throw new Error("Enter watermark text.");
    }
  }

  function buildPayload() {
    const formData = new FormData();

    if (activeTool === "images" || activeTool === "merge") {
      files.forEach((file) => formData.append("files", file));
    } else {
      formData.append("file", files[0]);
    }

    if (activeTool === "split") {
      formData.append("start", range.start);
      formData.append("end", range.end);
    }

    if (activeTool === "rotate") {
      formData.append("angle", rotation);
    }

    if (activeTool === "watermark") {
      formData.append("text", watermark.trim());
    }

    return formData;
  }

  function outputName(blob) {
    if (activeTool === "docx") {
      const baseName = files[0]?.name?.replace(/\.pdf$/i, "") || "converted";
      return `${baseName}.docx`;
    }

    const disposition = blob.type && currentTool.output;
    return disposition ? currentTool.output : "converted.pdf";
  }

  async function runTool() {
    setBusy(true);
    setMessage("Uploading to Python backend...");

    try {
      requireFiles();

      const response = await fetch(currentTool.endpoint, {
        method: "POST",
        body: buildPayload()
      });

      if (!response.ok) {
        const details = await response.json().catch(() => null);
        throw new Error(details?.detail || "The backend could not process this file.");
      }

      const blob = await response.blob();
      downloadBlob(blob, outputName(blob));
      setMessage("Done. Your download should start automatically.");
    } catch (error) {
      setMessage(error.message || "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  const CurrentIcon = currentTool.icon;

  return (
    <main className="app-shell">
      <section className="workspace">
        <aside className="sidebar liquid-panel" aria-label="PDF tools">
          <div className="brand">
            <div className="brand-mark">
              <FileArchive size={25} aria-hidden="true" />
            </div>
            <div>
              <p className="eyebrow">PDF Workshop</p>
              <h1>Liquid tools for exact document work</h1>
            </div>
          </div>

          <nav className="tool-list">
            {tools.map((tool) => {
              const Icon = tool.icon;
              return (
                <button
                  className={`tool-button ${activeTool === tool.id ? "active" : ""}`}
                  key={tool.id}
                  onClick={() => chooseTool(tool.id)}
                  type="button"
                  title={tool.summary}
                >
                  <Icon size={18} aria-hidden="true" />
                  <span>{tool.label}</span>
                </button>
              );
            })}
          </nav>

          <div className="server-note">
            <ServerCog size={18} aria-hidden="true" />
            <span>All file modification now runs in the Python backend.</span>
          </div>
        </aside>

        <section className="tool-panel liquid-panel">
          <div className="tool-header">
            <div className="tool-icon">
              <CurrentIcon size={30} aria-hidden="true" />
            </div>
            <div>
              <p className="eyebrow">Python processing</p>
              <h2>{currentTool.label}</h2>
              <p>{currentTool.summary}</p>
            </div>
          </div>

          <label className="drop-zone">
            <input
              ref={inputRef}
              type="file"
              accept={accepts[activeTool]}
              multiple={activeTool === "images" || activeTool === "merge"}
              onChange={onFilesSelected}
            />
            <span className="drop-icon">
              <UploadCloud size={36} aria-hidden="true" />
            </span>
            <span>Select {activeTool === "images" ? "images" : "PDF files"}</span>
            <small>{fileList}</small>
          </label>

          {activeTool === "split" && (
            <div className="control-row">
              <label>
                Start page
                <input
                  min="1"
                  type="number"
                  value={range.start}
                  onChange={(event) => setRange((value) => ({ ...value, start: event.target.value }))}
                />
              </label>
              <label>
                End page
                <input
                  min="1"
                  type="number"
                  value={range.end}
                  onChange={(event) => setRange((value) => ({ ...value, end: event.target.value }))}
                />
              </label>
            </div>
          )}

          {activeTool === "rotate" && (
            <div className="control-row">
              <label>
                Rotation
                <select value={rotation} onChange={(event) => setRotation(event.target.value)}>
                  <option value="90">90 degrees</option>
                  <option value="180">180 degrees</option>
                  <option value="270">270 degrees</option>
                </select>
              </label>
            </div>
          )}

          {activeTool === "watermark" && (
            <div className="control-row">
              <label className="wide">
                Watermark text
                <input
                  maxLength="80"
                  type="text"
                  value={watermark}
                  onChange={(event) => setWatermark(event.target.value)}
                />
              </label>
            </div>
          )}

          <div className="action-row">
            <button className="primary-action" disabled={busy} onClick={runTool} type="button">
              {busy ? (
                <Loader2 className="spin" size={18} aria-hidden="true" />
              ) : (
                <ArrowDownToLine size={18} aria-hidden="true" />
              )}
              <span>{busy ? "Processing" : "Process file"}</span>
            </button>
            <p className="status" role="status">{message}</p>
          </div>
        </section>
      </section>
    </main>
  );
}
