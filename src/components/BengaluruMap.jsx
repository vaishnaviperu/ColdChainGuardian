import React from "react";
import { MapContainer, TileLayer, Marker, Popup, Polyline } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import L from "leaflet";

// Fix default Leaflet marker assets in Vite.
const markerIcon = new L.Icon({
  iconUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png",
  iconRetinaUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png",
  shadowUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png",
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
});

const locations = [
  {
    id: "WH-01",
    name: "North-West Cold Store",
    area: "Yeshwanthpur",
    type: "Warehouse",
    position: [13.0285, 77.5462],
  },
  {
    id: "WH-02",
    name: "East Cold Store",
    area: "Whitefield",
    type: "Warehouse",
    position: [12.9700, 77.7150],
  },
  {
    id: "DL-01",
    name: "North Medical Centre",
    area: "Hebbal",
    type: "Delivery",
    position: [13.0357, 77.5970],
  },
  {
    id: "DL-02",
    name: "East Medical Centre",
    area: "Indiranagar",
    type: "Delivery",
    position: [12.9699, 77.6499],
  },
  {
    id: "DL-03",
    name: "South Medical Centre",
    area: "Jayanagar",
    type: "Delivery",
    position: [12.9250, 77.5950],
  },
  {
    id: "DL-04",
    name: "Central Medical Centre",
    area: "Koramangala",
    type: "Delivery",
    position: [12.9352, 77.6245],
  },
  {
    id: "DL-05",
    name: "South-East Medical Centre",
    area: "Electronic City",
    type: "Delivery",
    position: [12.8452, 77.6602],
  },
];

export default function BengaluruMap() {
  return (
    <div className="network-map">
      <MapContainer
        center={[12.9716, 77.5946]}
        zoom={11}
        scrollWheelZoom={true}
        style={{ height: "100%", width: "100%" }}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {locations.map((location) => (
          <Marker
            key={location.id}
            position={location.position}
            icon={markerIcon}
          >
            <Popup>
              <strong>{location.id}</strong>
              <br />
              {location.name}
              <br />
              {location.area}
              <br />
              {location.type}
            </Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  );
}

