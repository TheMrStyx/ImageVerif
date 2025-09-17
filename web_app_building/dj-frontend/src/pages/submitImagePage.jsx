import React, { useState } from "react";

export default function SubmitImagePage() {
  const [binFile, setBinFile] = useState(null);
  const [imageFile, setImageFile] = useState(null);
  const [result, setResult] = useState("");
  const [loading, setLoading] = useState(false);
  const [userPubKey, setUserPubKey] = useState("");
  const [tag, setTag] = useState(localStorage.getItem("user_tag") || "");


  const handleBinFile = (e) => {
    const file = e.target.files[0];
    setBinFile(file);

    setUserPubKey(file ? file.name : "");
  };

  const handleImageFile = (e) => {
    const file = e.target.files[0];
    setImageFile(file);
  };

  const handleTagChange = (e) => {
    setTag(e.target.value);
    localStorage.setItem("user_tag", e.target.value);
  };

  const handleSubmit = async (e) => {
  e.preventDefault();
  if (!binFile || !imageFile || !tag) return setResult("Please select both files and enter a tag.");
  setLoading(true);
  setResult("");

  const formData = new FormData();
  formData.append("userbin", binFile);
  formData.append("file", imageFile);
  formData.append("tag", tag);

  try {
    const res = await fetch("http://localhost:8000/api/submit-image/", {
      method: "POST",
      body: formData,
    });
    const data = await res.json();
    if (data.success) {
      setResult("Image uploaded and verified successfully! Image ID: " + data.image_id);
    } else {
      setResult("Error: " + (data.error || "Unknown error"));
    }
  } catch (err) {
    setResult("Network or server error.");
  } finally {
    setLoading(false);
  }
};


  return (
    <div className="container py-5">
      <h2>Submit Image for Authenticity Check</h2>
      <form onSubmit={handleSubmit}>
        <div className="mb-3">
          <label className="form-label"><b>Upload Your .bin File (User Key):</b></label>
          <input
            type="file"
            className="form-control"
            accept=".bin"
            required
            onChange={handleBinFile}
          />
          {userPubKey && (
            <div className="alert alert-secondary mt-2">
              <strong>User Key File:</strong> {userPubKey}
            </div>
          )}
        </div>
        <div className="mb-3">
          <label className="form-label"><b>Tag (for your image):</b></label>
          <input
            type="text"
            className="form-control"
            value={tag}
            required
            onChange={handleTagChange}
            placeholder="Enter a tag for your image"
          />
        </div>
        <div className="mb-3">
          <label className="form-label"><b>Upload Image to Submit:</b></label>
          <input
            type="file"
            className="form-control"
            required
            onChange={handleImageFile}
          />
        </div>
        <button type="submit" className="btn btn-success" disabled={loading}>
          {loading ? "Submitting..." : "Submit Image"}
        </button>
      </form>
      {result && <div className="alert alert-info mt-3">{result}</div>}
    </div>
  );
}
