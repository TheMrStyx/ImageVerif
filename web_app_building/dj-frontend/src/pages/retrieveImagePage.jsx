import React, { useState } from "react";

export default function RetrieveImagePage() {
  const [binFile, setBinFile] = useState(null);
  const [tag, setTag] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleBinFile = (e) => {
    setBinFile(e.target.files[0]);
    setError("");
  };

  const handleRetrieve = async (e) => {
    e.preventDefault();
    setError("");

    if (!binFile || !tag) {
      setError("Please select your .bin user key file and enter a tag.");
      return;
    }
    setLoading(true);

    const formData = new FormData();
    formData.append("binfile", binFile);
    formData.append("tag", tag);

    try {
      const res = await fetch("http://localhost:8000/api/download-encrypted-image-and-signature/", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        let errorMsg = "Server or network error.";
        try {
          const data = await res.json();
          errorMsg = data.error || errorMsg;
        } catch (err) {
          try {
            errorMsg = await res.text();
          } catch (_) {}
        }
        setError(errorMsg);
        return;
      }


      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "image_and_signature.zip";
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      setError(""); // Clear error if success!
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
          <label className="form-label"><b>Upload Your .bin File (User Key):</b></label>
          <input
            type="file"
            className="form-control"
            accept=".bin"
            required
            onChange={handleBinFile}
          />
        </div>
        <div className="mb-3">
          <label className="form-label"><b>Tag (image name/identifier):</b></label>
          <input
            type="text"
            className="form-control"
            value={tag}
            required
            onChange={(e) => setTag(e.target.value)}
            placeholder="Enter your image tag"
          />
        </div>
        <button type="submit" className="btn btn-primary" disabled={loading}>
          {loading ? "Retrieving..." : "Retrieve Encrypted Files"}
        </button>
      </form>
      {error && <div className="alert alert-danger mt-3">{error}</div>}
      <div className="mt-4">
        <small>
          <b>Note:</b> The downloaded file is a ZIP containing your AES-encrypted image and digital signature.
        </small>
      </div>
    </div>
  );
}
