import React, { useState, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { Phone, MapPin, Navigation, AlertTriangle, ShieldCheck, Search, RefreshCw } from "lucide-react";
import { useSOS } from "../context/SOSContext";
import { useAuth } from "../context/AuthContext";
import { BUNDLED_HELPLINES, BundledHelpline } from "../data/bundledHelplines";
import { getHelplines } from "../api/resources";
import { geocodeLocation } from "../api/hospitals";
import { HospitalResult, GeocodeResult, HelplineItem } from "../api/types";
import {
  getNearbyVerifiedFacilities,
  searchVerifiedFacilities,
  POPULAR_CAMPUS_CITIES,
} from "../data/verifiedFacilities";
import { HospitalMap } from "./HospitalMap";

export const SOSModal: React.FC = () => {
  const { t } = useTranslation();
  const { isOpen, closeSOS, triggerReason } = useSOS();
  const { language } = useAuth();

  const [helplines, setHelplines] = useState<BundledHelpline[] | HelplineItem[]>(BUNDLED_HELPLINES);
  const [hospitals, setHospitals] = useState<HospitalResult[]>([]);
  const [isLoadingHospitals, setIsLoadingHospitals] = useState(false);
  const [userCoords, setUserCoords] = useState<{ lat: number; lon: number } | null>(null);

  // Manual city / text search state
  const [, setShowGeocodeSearch] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [isSearchingGeocode, setIsSearchingGeocode] = useState(false);
  const [geocodeResults, setGeocodeResults] = useState<GeocodeResult[]>([]);

  // Fetch live helplines on open; fallback to bundled on failure
  useEffect(() => {
    if (!isOpen) return;

    let isMounted = true;
    getHelplines(language)
      .then((data) => {
        if (isMounted && data && data.length > 0) {
          setHelplines(data);
        }
      })
      .catch(() => {
        if (isMounted) {
          setHelplines(BUNDLED_HELPLINES);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [isOpen, language]);

  if (!isOpen) return null;

  const handleRequestLocation = () => {
    setIsLoadingHospitals(true);

    if (!navigator.geolocation) {
      setIsLoadingHospitals(false);
      setShowGeocodeSearch(true);
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const { latitude, longitude } = pos.coords;
        setUserCoords({ lat: latitude, lon: longitude });
        const nearby = getNearbyVerifiedFacilities(latitude, longitude, 10);
        setHospitals(nearby);
        setIsLoadingHospitals(false);
      },
      () => {
        // Gracefully open manual input with zero error boxes
        setIsLoadingHospitals(false);
        setShowGeocodeSearch(true);
      },
      { timeout: 8000, enableHighAccuracy: true, maximumAge: 60000 }
    );
  };

  const handleSelectCity = (city: { name: string; lat: number; lon: number }) => {
    setIsLoadingHospitals(true);
    setUserCoords({ lat: city.lat, lon: city.lon });
    const nearby = getNearbyVerifiedFacilities(city.lat, city.lon, 10);
    setHospitals(nearby);
    setIsLoadingHospitals(false);
  };

  const handleGeocodeSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleanQ = searchQuery.trim();
    if (!cleanQ || cleanQ.length < 2) return;

    setIsSearchingGeocode(true);
    try {
      const res = await geocodeLocation(cleanQ).catch(() => null);
      if (res && res.results && res.results.length > 0) {
        if (res.results.length === 1) {
          const target = res.results[0];
          setUserCoords({ lat: target.lat, lon: target.lon });
          setHospitals(getNearbyVerifiedFacilities(target.lat, target.lon, 10));
          setGeocodeResults([]);
        } else {
          setGeocodeResults(res.results);
        }
      } else {
        const searchRes = searchVerifiedFacilities(cleanQ);
        if (searchRes.centerLat && searchRes.centerLon) {
          setUserCoords({ lat: searchRes.centerLat, lon: searchRes.centerLon });
        }
        setHospitals(searchRes.results);
      }
    } finally {
      setIsSearchingGeocode(false);
    }
  };

  const handleSelectGeocode = (item: GeocodeResult) => {
    setGeocodeResults([]);
    setUserCoords({ lat: item.lat, lon: item.lon });
    setHospitals(getNearbyVerifiedFacilities(item.lat, item.lon, 10));
  };

  return (
    <div
      className="fixed inset-0 z-50 overflow-y-auto bg-slate-900/80 backdrop-blur-md flex items-center justify-center p-3 sm:p-4 lg:p-6"
      role="dialog"
      aria-modal="true"
      aria-labelledby="sos-modal-title"
    >
      <div className="bg-white rounded-3xl max-w-2xl lg:max-w-6xl w-full max-h-[92vh] overflow-y-auto shadow-2xl border border-rose-200 flex flex-col">
        {/* Calming, compassionate header */}
        <div className="bg-gradient-to-r from-rose-600 via-rose-500 to-amber-500 text-white p-6 rounded-t-3xl relative shrink-0">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-white/20 rounded-2xl backdrop-blur-sm shrink-0">
              <ShieldCheck className="w-8 h-8 sm:w-10 sm:h-10 text-white" />
            </div>
            <div>
              <h2 id="sos-modal-title" className="text-xl sm:text-2xl lg:text-3xl font-extrabold tracking-tight">
                {t("sos.modalTitle")}
              </h2>
              <p className="text-xs sm:text-sm text-rose-50 mt-1 max-w-3xl leading-relaxed">
                {triggerReason || t("sos.modalSubtitle")}
              </p>
            </div>
          </div>
        </div>

        {/* Modal content body: Two Columns on Desktop (lg:grid lg:grid-cols-12 gap-8) */}
        <div className="p-4 sm:p-6 lg:p-8 flex-1 overflow-y-auto">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
            {/* LEFT COLUMN (lg:col-span-6): Emergency 112 Banner + 24/7 Helplines */}
            <div className="lg:col-span-6 space-y-6">
              {/* Emergency 112 Banner */}
              <div className="bg-rose-50 border-2 border-rose-200 rounded-2xl p-4 sm:p-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 shadow-xs">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 bg-rose-600 text-white rounded-xl shrink-0">
                    <AlertTriangle className="w-6 h-6" />
                  </div>
                  <div>
                    <h3 className="font-bold text-rose-950 text-base">
                      {t("sos.emergencyTitle")}
                    </h3>
                    <p className="text-xs text-rose-700 leading-snug">
                      National emergency response across India (Police, Ambulance, Fire)
                    </p>
                  </div>
                </div>
                <a
                  href="tel:112"
                  className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-5 py-3 bg-rose-600 hover:bg-rose-700 text-white font-bold rounded-xl shadow-md touch-target transition-colors shrink-0"
                >
                  <Phone className="w-5 h-5 animate-pulse" />
                  <span>Call 112</span>
                </a>
              </div>

              {/* 24/7 Verified Helplines List */}
              <div className="space-y-3">
                <h3 className="text-base font-bold text-slate-800 flex items-center gap-2">
                  <Phone className="w-5 h-5 text-brand-600" />
                  <span>{t("sos.officialHelplines")}</span>
                </h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {helplines.map((h, i) => {
                    const desc =
                      typeof h.description === "object"
                        ? h.description[language] || h.description.en
                        : h.description;
                    const hours =
                      typeof h.hours === "object"
                        ? h.hours[language] || h.hours.en
                        : h.hours;
                    return (
                      <div
                        key={i}
                        className="border border-slate-200 rounded-2xl p-3.5 bg-slate-50/70 hover:bg-white hover:border-brand-300 transition-all flex flex-col justify-between shadow-2xs"
                      >
                        <div>
                          <div className="flex justify-between items-start gap-1">
                            <h4 className="font-bold text-slate-900 text-sm leading-tight">
                              {h.name}
                            </h4>
                            <span className="text-[10px] font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full border border-emerald-200 shrink-0">
                              {hours}
                            </span>
                          </div>
                          <p className="text-xs text-slate-600 mt-1 line-clamp-2 leading-relaxed">
                            {desc}
                          </p>
                        </div>
                        <div className="mt-3 pt-2.5 border-t border-slate-200/80 flex items-center justify-between">
                          <span className="font-mono text-xs font-bold text-slate-700">
                            {h.number}
                          </span>
                          <a
                            href={h.tel_link}
                            className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold rounded-lg touch-target shadow-2xs transition-colors"
                          >
                            <Phone className="w-3.5 h-3.5" />
                            <span>{t("sos.tapToCall")}</span>
                          </a>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>

            {/* RIGHT COLUMN (lg:col-span-6): Hospitals Search, Map & List */}
            <div className="lg:col-span-6 space-y-6 lg:border-l lg:border-slate-100 lg:pl-8">
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-base font-bold text-slate-800 flex items-center gap-2">
                    <MapPin className="w-5 h-5 text-emerald-600" />
                    <span>{t("sos.findHospitals")}</span>
                  </h3>
                  {hospitals.length > 0 && (
                    <button
                      type="button"
                      onClick={() => {
                        setHospitals([]);
                        setShowGeocodeSearch(true);
                      }}
                      className="inline-flex items-center gap-1 text-xs text-emerald-700 hover:text-emerald-800 font-semibold bg-emerald-50 px-2.5 py-1 rounded-lg border border-emerald-200 transition-colors"
                    >
                      <RefreshCw className="w-3 h-3" />
                      <span>Change Location</span>
                    </button>
                  )}
                </div>

                {/* Initial View & Location Triggers */}
                {hospitals.length === 0 && !isLoadingHospitals && (
                  <div className="space-y-4">
                    <button
                      type="button"
                      onClick={handleRequestLocation}
                      className="w-full inline-flex items-center justify-center gap-2 py-3.5 px-4 bg-emerald-600 hover:bg-emerald-700 text-white font-bold rounded-xl touch-target shadow-md transition-all hover:shadow-lg"
                    >
                      <MapPin className="w-5 h-5" />
                      <span>{t("sos.findHospitals")}</span>
                    </button>

                    {/* Clean Manual Selection (Always available & on location denial) */}
                    <div className="bg-slate-50 border border-slate-200/80 rounded-2xl p-4 space-y-3.5">
                      <div>
                        <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block mb-2">
                          Select Campus City:
                        </span>
                        <div className="flex flex-wrap gap-1.5">
                          {POPULAR_CAMPUS_CITIES.map((city) => (
                            <button
                              key={city.name}
                              type="button"
                              onClick={() => handleSelectCity(city)}
                              className="px-2.5 py-1 text-xs bg-white hover:bg-emerald-50 hover:text-emerald-700 hover:border-emerald-300 border border-slate-200 rounded-lg text-slate-700 font-medium transition-colors shadow-2xs"
                            >
                              {city.name}
                            </button>
                          ))}
                        </div>
                      </div>

                      <form onSubmit={handleGeocodeSearch} className="space-y-2 pt-1 border-t border-slate-200/60">
                        <label className="text-xs font-semibold text-slate-700 block">
                          {t("sos.searchByCity")}
                        </label>
                        <div className="flex gap-2">
                          <input
                            type="text"
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                            placeholder={t("sos.searchPlaceholder")}
                            className="flex-1 px-3 py-2 text-xs border border-slate-300 rounded-xl focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 bg-white"
                          />
                          <button
                            type="submit"
                            disabled={isSearchingGeocode || searchQuery.trim().length < 2}
                            className="px-4 py-2 bg-slate-800 hover:bg-slate-900 text-white text-xs font-bold rounded-xl touch-target disabled:opacity-50 flex items-center gap-1.5 shrink-0 transition-colors"
                          >
                            {isSearchingGeocode ? (
                              <div className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                            ) : (
                              <Search className="w-3.5 h-3.5" />
                            )}
                            <span>{t("sos.searchButton")}</span>
                          </button>
                        </div>
                      </form>
                    </div>

                    {geocodeResults.length > 1 && (
                      <div className="border border-slate-200 rounded-xl p-2 bg-slate-50 space-y-1">
                        <span className="text-[11px] text-slate-500 font-medium px-1">
                          Multiple matches found. Select your location:
                        </span>
                        {geocodeResults.map((r, i) => (
                          <button
                            key={i}
                            type="button"
                            onClick={() => handleSelectGeocode(r)}
                            className="w-full text-left p-2 hover:bg-white rounded-lg text-xs text-slate-800 flex items-center justify-between"
                          >
                            <span className="truncate">{r.name}</span>
                            <span className="text-brand-600 font-bold ml-2">Select</span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* Loading Spinner */}
                {isLoadingHospitals && (
                  <div className="p-8 bg-slate-50/80 border border-slate-200/60 rounded-2xl text-center space-y-3">
                    <div className="w-8 h-8 border-3 border-emerald-600 border-t-transparent rounded-full animate-spin mx-auto"></div>
                    <p className="text-xs font-semibold text-slate-700">{t("sos.locating")}</p>
                    <p className="text-[11px] text-slate-500">Computing distance to verified psychiatric and medical centers...</p>
                  </div>
                )}

                {/* Display Leaflet Map and Hospital Results */}
                {hospitals.length > 0 && !isLoadingHospitals && (
                  <div className="space-y-4">
                    {/* Leaflet Hospital Map */}
                    {userCoords && (
                      <HospitalMap
                        hospitals={hospitals}
                        userLat={userCoords.lat}
                        userLon={userCoords.lon}
                      />
                    )}

                    {/* Hospital List Items */}
                    <div className="space-y-3 max-h-[360px] overflow-y-auto pr-1">
                      {hospitals.map((fac, idx) => (
                        <div
                          key={`${fac.name}-${idx}`}
                          className="border border-slate-200 rounded-2xl p-4 bg-white shadow-2xs space-y-2.5 transition-all hover:border-emerald-300"
                        >
                          <div className="flex items-start justify-between gap-2">
                            <div className="flex-1 min-w-0">
                              <h4 className="font-bold text-slate-900 text-sm leading-snug">
                                {fac.name}
                              </h4>
                              <span
                                className={`inline-block text-[10px] uppercase font-bold px-2 py-0.5 rounded-full mt-1 ${
                                  fac.type === "psychiatric"
                                    ? "text-purple-700 bg-purple-50 border border-purple-200"
                                    : "text-emerald-700 bg-emerald-50 border border-emerald-200"
                                }`}
                              >
                                {fac.type === "psychiatric"
                                  ? t("sos.psychiatric")
                                  : t("sos.hospital")}
                              </span>
                            </div>
                            <span className="text-xs font-bold text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-lg shrink-0 font-mono border border-emerald-200">
                              {fac.distance_km} {t("sos.distance")}
                            </span>
                          </div>

                          {fac.address && (
                            <p className="text-xs text-slate-600 leading-relaxed flex items-start gap-1.5">
                              <MapPin className="w-3.5 h-3.5 text-slate-400 shrink-0 mt-0.5" />
                              <span>{fac.address}</span>
                            </p>
                          )}

                          <div className="flex items-center gap-2 pt-2 border-t border-slate-100">
                            {fac.phone && (
                              <a
                                href={`tel:${fac.phone.replace(/[^0-9+]/g, "")}`}
                                className="flex-1 py-2 px-3 bg-slate-100 hover:bg-slate-200 text-slate-800 rounded-xl text-xs font-bold text-center touch-target transition-colors flex items-center justify-center gap-1.5"
                              >
                                <Phone className="w-3.5 h-3.5 text-emerald-600" />
                                <span>{fac.phone}</span>
                              </a>
                            )}
                            <a
                              href={fac.directions_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="flex-1 py-2 px-3 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-xs font-bold text-center touch-target transition-colors flex items-center justify-center gap-1.5 shadow-2xs"
                            >
                              <Navigation className="w-3.5 h-3.5" />
                              <span>{t("sos.directions")}</span>
                            </a>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* Modal Footer with Explicit Dismissal */}
        <div className="p-4 sm:p-5 bg-slate-50 border-t border-slate-200 flex items-center justify-between rounded-b-3xl shrink-0">
          <span className="text-xs text-slate-500 hidden sm:inline">
            Zero-Knowledge: Your location coordinates are never saved to our database or logs.
          </span>
          <button
            type="button"
            onClick={closeSOS}
            className="w-full sm:w-auto px-6 py-2.5 bg-slate-200 hover:bg-slate-300 text-slate-800 font-bold text-xs rounded-xl touch-target transition-colors ml-auto"
          >
            {t("sos.imOkayForNow")}
          </button>
        </div>
      </div>
    </div>
  );
};
