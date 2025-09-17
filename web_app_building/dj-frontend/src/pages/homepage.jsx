import React from "react";
import { Link } from "react-router-dom";

export default function HomePage() {
  const [cameras, setCameras] = React.useState([]);
  const [pubKeys, setPubKeys] = React.useState([]);

  React.useEffect(() => {
    fetch("http://localhost:8000/api/cameras/")
      .then((res) => res.json())
      .then((data) => setCameras(data));

    fetch("http://localhost:8000/api/user-public-keys/")
      .then((res) => res.json())
      .then((data) => setPubKeys(data.pubkeys || []));
  }, []);

  return (
    <div className="container py-5">
      <h1>Home Page</h1>
      <p>Welcome to the image verificaiton home page</p>
      <Link to="/analyse" className="btn btn-primary mb-4">Go to Analyse</Link>




      <h3>Available Cameras:</h3> 
      <ul>
        {cameras.map((cam) => (
          <li key={cam.CamNum}>{cam.CamName}</li>
        ))}
      </ul>
      {/* registered public keys just for demo to prove  */}
      <h3 className="mt-4">Latest Registered User Public Key:</h3>
      <p className="mt-4">Please note these are just to prove local app and user reg work</p>
      {pubKeys.length === 0 ? (
        <p>No user public keys registered yet.</p>
      ) : (
        pubKeys.map((key, i) => (
          <pre key={i} style={{ background: "#f8f9fa", padding: "10px", borderRadius: "5px", overflowX: "auto" }}>
            {key}
          </pre>
        ))
      )}
    </div>
  );
}
