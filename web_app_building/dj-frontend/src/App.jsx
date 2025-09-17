import React from "react";
import { Routes, Route, Link } from "react-router-dom";
import HomePage from "./pages/homepage";
import AnalysePage from "./pages/analysepage";
import "bootstrap/dist/css/bootstrap.min.css";
import RetrieveImagePage from "./pages/retrieveImagePage";
import SubmitImagePage from "./pages/submitImagePage";
import VerifyUserPage from "./pages/verifyUserPage";

export default function App() {
  return (
    <>
      <nav className="navbar navbar-expand navbar-dark bg-dark px-3">
        <Link to="/" className="navbar-brand">ImgAuth</Link>
        <div className="navbar-nav">
          <Link to="/" className="nav-link">Home</Link>
          <Link to="/analyse" className="nav-link">Analyse</Link>
        <Link to="/verify-user" className="nav-link">Verify User & Tag</Link>
        <Link to="/submit-image" className="nav-link">Submit Image</Link>
        <Link to="/retrieve-image" className="nav-link">Retrieve My Image</Link>
        </div>
      </nav>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/analyse" element={<AnalysePage />} />
        <Route path="/verify-user" element={<VerifyUserPage/>} />
        <Route path="/submit-image" element={<SubmitImagePage />} />
        <Route path="/retrieve-image" element={<RetrieveImagePage />} />
      </Routes>
    </>
  );
}
