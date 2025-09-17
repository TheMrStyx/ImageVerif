import React, { useState } from "react";

export default function RetrieveImagePage() {
  const [binFile, setBinFile] = useState(null);
  const [tag, setTag] = useState("");
  const [imageInfo, setImageInfo] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleBinFile = (e) => {
    setBinFile(e.target.files[0]);
    setError("");
    setImageInfo(null);
  };

  const handleRetrieve = async (e) => {
    e.preventDefault();
    setError("");
    setImageInfo(null);
    setLoading(true);

    if (!binFile || !tag) {
      setError("Please select your .bin file and enter a tag.");
      setLoading(false);
      return;
    }

    const formData = new FormData();
    formData.append("binfile", binFile);
    formData.append("tag", tag);

    try {
      const res = await fetch("http://localhost:8000/api/get-image-by-tag/", {
        method: "POST",
        body: formData,
      });
      const data = await res.json();
      if (data.image_id) {
        setImageInfo(data);
      } else {
        setError(data.error || "Image not found.");
      }
    } catch (err) {
      setError("Server or network error.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container py-5">
      <h2>Retrieve Your Authenticated Image</h2>
      <form onSubmit={handleRetrieve}>
        <div className="mb-3">
          <label className="form-label"><b>Your .bin File (User Key):</b></label>
          <input
            type="file"
            className="form-control"
            accept=".bin"
            required
            onChange={handleBinFile}
          />
        </div>
        <div className="mb-3">
          <label className="form-label"><b>Tag</b></label>
          <input
            type="text"
            className="form-control"
            value={tag}
            onChange={(e) => setTag(e.target.value)}
            required
          />
        </div>
        <button type="submit" className="btn btn-primary" disabled={loading}>
          {loading ? "Retrieving..." : "Retrieve Image"}
        </button>
      </form>
      {error && <div className="alert alert-danger mt-3">{error}</div>}
      {imageInfo && (
        <div className="mt-4">
          <h4>Image Data</h4>
          <p><b>Image ID:</b> {imageInfo.image_id}</p>
          <p><b>Tag:</b> {imageInfo.tag}</p>
          {imageInfo.image_url && (
            <div>
              <b>Image:</b>
              <br />
              <img src={imageInfo.image_url} alt="User's" style={{ maxWidth: 400, maxHeight: 400 }} />
            </div>
          )}
          {imageInfo.watermark_url && (
            <div>
              <b>Watermarked:</b>
              <br />
              <img src={imageInfo.watermark_url} alt="Watermarked" style={{ maxWidth: 400, maxHeight: 400 }} />
            </div>
          )}
          {imageInfo.signature && (
            <div>
              <b>Signature:</b>
              <pre style={{ background: "#f8f9fa" }}>{imageInfo.signature}</pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}