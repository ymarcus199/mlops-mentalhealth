import React, { useEffect, useRef } from "react";
import L from "leaflet";
import { HospitalResult } from "../api/types";

// Fix Leaflet default marker icon path issue in Vite
delete (L.Icon.Default.prototype as unknown as { _getIconUrl?: unknown })._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
  iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
});

interface HospitalMapProps {
  userLat: number;
  userLon: number;
  hospitals: HospitalResult[];
}

export const HospitalMap: React.FC<HospitalMapProps> = ({ userLat, userLon, hospitals }) => {
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);

  useEffect(() => {
    if (!mapContainerRef.current) return;

    try {
      // Clean up previous map instance
      if (mapInstanceRef.current) {
        try {
          mapInstanceRef.current.remove();
        } catch {
          // Ignore Leaflet cleanup errors in headless/jsdom
        }
        mapInstanceRef.current = null;
      }

      const map = L.map(mapContainerRef.current).setView([userLat, userLon], 13);
      mapInstanceRef.current = map;

      // OSM Tile Layer
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
        maxZoom: 18,
      }).addTo(map);

      // User location marker (blue circle)
      L.circleMarker([userLat, userLon], {
        radius: 8,
        fillColor: "#0284c7",
        color: "#ffffff",
        weight: 2,
        opacity: 1,
        fillOpacity: 0.9,
      })
        .addTo(map)
        .bindPopup("<b>Your Location</b>");

      // Hospital markers
      hospitals.forEach((h) => {
        const marker = L.marker([h.lat, h.lon]).addTo(map);
        const popupContent = `
          <div style="font-size: 13px;">
            <b>${h.name}</b><br/>
            <span style="color: #64748b;">${h.distance_km} km away</span><br/>
            ${h.address ? `<span>${h.address}</span><br/>` : ""}
            ${h.phone ? `<a href="tel:${h.phone}" style="color: #0284c7; text-decoration: underline;">Call: ${h.phone}</a><br/>` : ""}
            <a href="${h.directions_url}" target="_blank" rel="noopener noreferrer" style="color: #059669; text-decoration: underline;">Directions</a>
          </div>
        `;
        marker.bindPopup(popupContent);
      });
    } catch {
      // If Leaflet fails to initialize, the list view remains fully functional
    }

    return () => {
      if (mapInstanceRef.current) {
        try {
          mapInstanceRef.current.remove();
        } catch {
          // Leaflet cleanup may fail in headless/JSDOM environments
        }
        mapInstanceRef.current = null;
      }
    };
  }, [userLat, userLon, hospitals]);

  return (
    <div
      ref={mapContainerRef}
      className="w-full h-56 rounded-xl border border-slate-200 shadow-inner z-0 my-3"
      aria-label="Map of nearby hospitals"
    />
  );
};

