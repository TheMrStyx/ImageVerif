import React from "react";

export default function AnalysePage() {
  const [result, setResult] = React.useState(null);
  const [loading, setLoading] = React.useState(false);
  const [fileName, setFileName] = React.useState("");

  // Handle file selection and update fileName state immediately
  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      setFileName(file.name);
    } else {
      setFileName("");
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const file = e.target.elements.file.files[0];
    if (!file) return;
    setLoading(true);
    setResult(null);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch("http://localhost:8000/api/analyse-image/", {
        method: "POST",
        body: formData,
      });
      if (!response.ok) throw new Error("Server error");
      const data = await response.json();
      setResult(data);
    } catch (err) {
      setResult({ error: err.message });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container py-5">
      <h1>Analyse Image</h1>
      <form onSubmit={handleSubmit}>
        <div className="mb-3">
          <input
            type="file"
            name="file"
            className="form-control"
            accept=".rw2,.cr2"
            required
            onChange={handleFileChange}
          />
        </div>
        <button type="submit" className="btn btn-success" disabled={loading}>
          {loading ? "Analysing..." : "Analyse"}
        </button>
      </form>
      {/* Display the file name as soon as a file is chosen */}
      {fileName && (
        <div className="alert alert-info mt-3">
          Selected file: <b>{fileName}</b>
        </div>
      )}

      <div className="mt-4">
        {/* Error handling */}
        {result && result.error && (
          <div className="alert alert-danger">{result.error}</div>
        )}

        {/* Pass/fail message */}
        {result && result.final_message && (
          <div
            className={`alert ${
              result.final_message.includes("passes")
                ? "alert-success"
                : "alert-danger"
            }`}
          >
            <h5>{result.final_message}</h5>
          </div>
        )}

        {/* Extra analysis details */}
        {result && result.exif_messages && (
          <div className="alert alert-secondary">
            <h6>Analysis Details:</h6>
            <ul>
              {result.exif_messages.map((msg, i) => (
                <li key={i}>{msg}</li>
              ))}
            </ul>
          </div>
        )}

        {result && result.unique_id && (
          <div className="alert alert-info">
            <b>Unique ID:</b> {result.unique_id}
          </div>
        )}

        {result && typeof result.pixel_difference_pct === "number" && (
          <div className="alert alert-warning">
            <b>Pixel Difference:</b> {result.pixel_difference_pct}%
          </div>
        )}
      </div>
    </div>
  );
}
