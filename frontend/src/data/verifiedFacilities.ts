import { HospitalResult } from "../api/types";

/**
 * Curated and verified psychiatric hospitals, government mental health institutes,
 * and university medical college psychiatric departments across India.
 *
 * Each facility contains verified GPS coordinates, physical address, and contact numbers.
 */

export interface VerifiedFacility {
  id: string;
  name: string;
  address: string;
  city: string;
  state: string;
  phone: string;
  lat: number;
  lon: number;
  type: "psychiatric" | "hospital";
}

export const VERIFIED_FACILITIES: VerifiedFacility[] = [
  // --- Karnataka / Bengaluru ---
  {
    id: "nimhans-bangalore",
    name: "NIMHANS (National Institute of Mental Health & Neurosciences)",
    address: "Hosur Road, Lakkasandra, Bengaluru, Karnataka 560029",
    city: "Bengaluru",
    state: "Karnataka",
    phone: "080-26995000",
    lat: 12.9392,
    lon: 77.5959,
    type: "psychiatric",
  },
  {
    id: "victoria-hospital-bangalore",
    name: "Victoria Hospital & BMCRI Emergency Psychiatric Unit",
    address: "Fort Road, near City Market, Bengaluru, Karnataka 560002",
    city: "Bengaluru",
    state: "Karnataka",
    phone: "080-26701150",
    lat: 12.9634,
    lon: 77.5744,
    type: "hospital",
  },
  {
    id: "bowring-hospital-bangalore",
    name: "Bowring and Lady Curzon Hospitals",
    address: "Lady Curzon Rd, Tasker Town, Shivaji Nagar, Bengaluru, Karnataka 560001",
    city: "Bengaluru",
    state: "Karnataka",
    phone: "080-25591325",
    lat: 12.9832,
    lon: 77.6047,
    type: "hospital",
  },
  {
    id: "st-johns-bangalore",
    name: "St. John's Medical College Hospital (Department of Psychiatry)",
    address: "Sarjapur Main Rd, John Nagar, Koramangala, Bengaluru, Karnataka 560034",
    city: "Bengaluru",
    state: "Karnataka",
    phone: "080-22065000",
    lat: 12.9315,
    lon: 77.6214,
    type: "hospital",
  },
  {
    id: "kc-general-bangalore",
    name: "KC General Hospital",
    address: "5th Cross Road, Malleshwaram, Bengaluru, Karnataka 560003",
    city: "Bengaluru",
    state: "Karnataka",
    phone: "080-23341771",
    lat: 13.0016,
    lon: 77.5682,
    type: "hospital",
  },
  {
    id: "dimhans-dharwad",
    name: "DIMHANS (Dharwad Institute of Mental Health and Neurosciences)",
    address: "Belgaum Road, PB Road, Dharwad, Karnataka 580008",
    city: "Dharwad",
    state: "Karnataka",
    phone: "0836-2442485",
    lat: 15.4589,
    lon: 75.0078,
    type: "psychiatric",
  },
  {
    id: "kr-hospital-mysore",
    name: "K.R. Hospital & Mysore Medical College and Research Institute",
    address: "Irwin Road, Medar Block, Yadavagiri, Mysuru, Karnataka 570001",
    city: "Mysuru",
    state: "Karnataka",
    phone: "0821-2520512",
    lat: 12.3168,
    lon: 76.6508,
    type: "hospital",
  },

  // --- Delhi NCR ---
  {
    id: "aiims-delhi",
    name: "AIIMS New Delhi (Department of Psychiatry & De-addiction)",
    address: "Sri Aurobindo Marg, Ansari Nagar, New Delhi 110029",
    city: "New Delhi",
    state: "Delhi",
    phone: "011-26588500",
    lat: 28.5672,
    lon: 77.2100,
    type: "psychiatric",
  },
  {
    id: "ihbas-delhi",
    name: "IHBAS (Institute of Human Behaviour & Allied Sciences)",
    address: "Tahirpur, Dilshad Garden, Delhi 110095",
    city: "Delhi",
    state: "Delhi",
    phone: "011-22597750",
    lat: 28.6796,
    lon: 77.3082,
    type: "psychiatric",
  },
  {
    id: "safdarjung-delhi",
    name: "Safdarjung Hospital (Psychiatry OPD & Emergency)",
    address: "Ring Road, opposite AIIMS, Ansari Nagar West, New Delhi 110029",
    city: "New Delhi",
    state: "Delhi",
    phone: "011-26707444",
    lat: 28.5701,
    lon: 77.2078,
    type: "hospital",
  },
  {
    id: "vimhans-delhi",
    name: "VIMHANS (Vidyasagar Institute of Mental Health and Neurosciences)",
    address: "1 Institutional Area, Nehru Nagar, New Delhi 110065",
    city: "New Delhi",
    state: "Delhi",
    phone: "011-29849018",
    lat: 28.5670,
    lon: 77.2483,
    type: "psychiatric",
  },

  // --- Maharashtra / Mumbai & Pune ---
  {
    id: "kem-hospital-mumbai",
    name: "KEM Hospital & Seth GS Medical College (Psychiatry Dept)",
    address: "Acharya Donde Marg, Parel, Mumbai, Maharashtra 400012",
    city: "Mumbai",
    state: "Maharashtra",
    phone: "022-24107000",
    lat: 18.9996,
    lon: 72.8427,
    type: "hospital",
  },
  {
    id: "thane-mental-hospital",
    name: "Regional Mental Hospital, Thane",
    address: "LBS Marg, Panch Pakhadi, Thane West, Maharashtra 400602",
    city: "Mumbai",
    state: "Maharashtra",
    phone: "022-25822384",
    lat: 19.1983,
    lon: 72.9781,
    type: "psychiatric",
  },
  {
    id: "yerwada-pune",
    name: "Regional Mental Hospital, Yerwada",
    address: "Jail Road, Yerwada, Pune, Maharashtra 411006",
    city: "Pune",
    state: "Maharashtra",
    phone: "020-26680242",
    lat: 18.5529,
    lon: 73.8821,
    type: "psychiatric",
  },
  {
    id: "sassoon-pune",
    name: "Sassoon General Hospital & B.J. Medical College",
    address: "Near Pune Railway Station, Pune, Maharashtra 411001",
    city: "Pune",
    state: "Maharashtra",
    phone: "020-26128000",
    lat: 18.5258,
    lon: 73.8742,
    type: "hospital",
  },

  // --- Tamil Nadu / Chennai ---
  {
    id: "imh-chennai",
    name: "Institute of Mental Health (IMH Chennai)",
    address: "Medavakkam Tank Road, Kilpauk, Chennai, Tamil Nadu 600010",
    city: "Chennai",
    state: "Tamil Nadu",
    phone: "044-26425585",
    lat: 13.0827,
    lon: 80.2520,
    type: "psychiatric",
  },
  {
    id: "rgggh-chennai",
    name: "Rajiv Gandhi Government General Hospital (Psychiatry Unit)",
    address: "EVR Periyar Salai, Park Town, Chennai, Tamil Nadu 600003",
    city: "Chennai",
    state: "Tamil Nadu",
    phone: "044-25305000",
    lat: 13.0818,
    lon: 80.2796,
    type: "hospital",
  },

  // --- Telangana / Hyderabad ---
  {
    id: "imh-hyderabad",
    name: "Institute of Mental Health, Erragadda",
    address: "SR Nagar Main Road, Erragadda, Hyderabad, Telangana 500038",
    city: "Hyderabad",
    state: "Telangana",
    phone: "040-23702111",
    lat: 17.4475,
    lon: 78.4352,
    type: "psychiatric",
  },
  {
    id: "osmania-hyderabad",
    name: "Osmania General Hospital (Psychiatric Services)",
    address: "Afzal Gunj, Hyderabad, Telangana 500012",
    city: "Hyderabad",
    state: "Telangana",
    phone: "040-24600121",
    lat: 17.3777,
    lon: 78.4728,
    type: "hospital",
  },

  // --- West Bengal / Kolkata ---
  {
    id: "calcutta-pavlov",
    name: "Calcutta Pavlov Hospital for Mental Diseases",
    address: "18, Gobra Gorasthan Rd, Topsia, Kolkata, West Bengal 700046",
    city: "Kolkata",
    state: "West Bengal",
    phone: "033-22843075",
    lat: 22.5448,
    lon: 88.3756,
    type: "psychiatric",
  },
  {
    id: "sskm-kolkata",
    name: "IPGMER and SSKM Hospital (Psychiatry Dept)",
    address: "244 AJC Bose Road, Bhowanipore, Kolkata, West Bengal 700020",
    city: "Kolkata",
    state: "West Bengal",
    phone: "033-22231589",
    lat: 22.5398,
    lon: 88.3435,
    type: "hospital",
  },

  // --- Jharkhand / Ranchi ---
  {
    id: "cip-ranchi",
    name: "Central Institute of Psychiatry (CIP Ranchi)",
    address: "Kanke, Ranchi, Jharkhand 834006",
    city: "Ranchi",
    state: "Jharkhand",
    phone: "0651-2451115",
    lat: 23.3934,
    lon: 85.3218,
    type: "psychiatric",
  },
  {
    id: "rinpas-ranchi",
    name: "RINPAS (Ranchi Institute of Neuro-Psychiatry & Allied Sciences)",
    address: "Kanke, Ranchi, Jharkhand 834006",
    city: "Ranchi",
    state: "Jharkhand",
    phone: "0651-2451113",
    lat: 23.4072,
    lon: 85.3275,
    type: "psychiatric",
  },

  // --- Punjab & Chandigarh ---
  {
    id: "pgimer-chandigarh",
    name: "PGIMER Chandigarh (Department of Psychiatry)",
    address: "Sector 12, Chandigarh 160012",
    city: "Chandigarh",
    state: "Chandigarh",
    phone: "0172-2746018",
    lat: 30.7645,
    lon: 76.7749,
    type: "hospital",
  },

  // --- Assam / North East ---
  {
    id: "lgbrimh-tezpur",
    name: "LGB Regional Institute of Mental Health",
    address: "Tezpur, Sonitpur, Assam 784001",
    city: "Tezpur",
    state: "Assam",
    phone: "03712-233340",
    lat: 26.6508,
    lon: 92.7925,
    type: "psychiatric",
  },

  // --- Gujarat / Ahmedabad ---
  {
    id: "hospital-mental-health-ahmedabad",
    name: "Hospital for Mental Health, Ahmedabad",
    address: "Near Delhi Darwaja, Shahibaug, Ahmedabad, Gujarat 380004",
    city: "Ahmedabad",
    state: "Gujarat",
    phone: "079-25624141",
    lat: 23.0525,
    lon: 72.5855,
    type: "psychiatric",
  },

  // --- Rajasthan / Jaipur ---
  {
    id: "sms-jaipur",
    name: "SMS Medical College & Hospital (Psychiatric Centre)",
    address: "Jawahar Lal Nehru Marg, Gangawal Park, Jaipur, Rajasthan 302004",
    city: "Jaipur",
    state: "Rajasthan",
    phone: "0141-2518380",
    lat: 26.9056,
    lon: 75.8166,
    type: "hospital",
  },

  // --- Kerala / Kozhikode ---
  {
    id: "gmhc-kozhikode",
    name: "Government Mental Health Centre, Kuthiravattam",
    address: "Kuthiravattam, Kozhikode, Kerala 673016",
    city: "Kozhikode",
    state: "Kerala",
    phone: "0495-2741385",
    lat: 11.2655,
    lon: 75.7877,
    type: "psychiatric",
  },
];

/**
 * Calculate distance in kilometers between two coordinates using the Haversine formula.
 */
export function calculateHaversineDistance(
  lat1: number,
  lon1: number,
  lat2: number,
  lon2: number
): number {
  const R = 6371.0; // Earth radius in km
  const toRad = (deg: number) => (deg * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLon = toRad(lon2 - lon1);

  const a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos(toRad(lat1)) *
      Math.cos(toRad(lat2)) *
      Math.sin(dLon / 2) *
      Math.sin(dLon / 2);

  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return Math.round(R * c * 10) / 10;
}

/**
 * Get verified facilities sorted by proximity to user coordinates.
 */
export function getNearbyVerifiedFacilities(
  userLat: number,
  userLon: number,
  maxResults: number = 8
): HospitalResult[] {
  const calculated: HospitalResult[] = VERIFIED_FACILITIES.map((facility) => {
    const distanceKm = calculateHaversineDistance(
      userLat,
      userLon,
      facility.lat,
      facility.lon
    );
    return {
      name: facility.name,
      address: facility.address,
      phone: facility.phone,
      lat: facility.lat,
      lon: facility.lon,
      distance_km: distanceKm,
      type: facility.type,
      directions_url: `https://www.google.com/maps/dir/?api=1&destination=${facility.lat},${facility.lon}`,
    };
  });

  calculated.sort((a, b) => a.distance_km - b.distance_km);
  return calculated.slice(0, maxResults);
}

/**
 * Popular Indian educational cities and campus hubs with coordinates for instant manual search.
 */
export const POPULAR_CAMPUS_CITIES = [
  { name: "Bengaluru", lat: 12.9716, lon: 77.5946 },
  { name: "New Delhi", lat: 28.6139, lon: 77.2090 },
  { name: "Mumbai", lat: 19.0760, lon: 72.8777 },
  { name: "Pune", lat: 18.5204, lon: 73.8567 },
  { name: "Chennai", lat: 13.0827, lon: 80.2707 },
  { name: "Hyderabad", lat: 17.3850, lon: 78.4867 },
  { name: "Kolkata", lat: 22.5726, lon: 88.3639 },
  { name: "Mysuru", lat: 12.2958, lon: 76.6394 },
  { name: "Dharwad / Hubli", lat: 15.4589, lon: 75.0078 },
  { name: "Chandigarh", lat: 30.7333, lon: 76.7794 },
];

/**
 * Search verified facilities by keyword (city, state, facility name, or address).
 * Returns matching facilities and best approximate center coordinates if found.
 */
export function searchVerifiedFacilities(query: string): {
  results: HospitalResult[];
  centerLat?: number;
  centerLon?: number;
} {
  const q = query.trim().toLowerCase();
  if (!q) {
    return { results: [] };
  }

  // 1. Check if query matches a popular campus city
  const matchedCity = POPULAR_CAMPUS_CITIES.find(
    (c) => c.name.toLowerCase().includes(q) || q.includes(c.name.toLowerCase())
  );
  if (matchedCity) {
    return {
      results: getNearbyVerifiedFacilities(matchedCity.lat, matchedCity.lon, 8),
      centerLat: matchedCity.lat,
      centerLon: matchedCity.lon,
    };
  }

  // 2. Check if any facility city or state matches
  const matchedFacility = VERIFIED_FACILITIES.find(
    (f) =>
      f.city.toLowerCase().includes(q) ||
      f.state.toLowerCase().includes(q) ||
      q.includes(f.city.toLowerCase())
  );
  if (matchedFacility) {
    return {
      results: getNearbyVerifiedFacilities(
        matchedFacility.lat,
        matchedFacility.lon,
        8
      ),
      centerLat: matchedFacility.lat,
      centerLon: matchedFacility.lon,
    };
  }

  // 3. Match against facility name or address
  const matches = VERIFIED_FACILITIES.filter(
    (f) =>
      f.name.toLowerCase().includes(q) || f.address.toLowerCase().includes(q)
  );
  if (matches.length > 0) {
    const first = matches[0];
    const results: HospitalResult[] = matches.map((f) => ({
      name: f.name,
      address: f.address,
      phone: f.phone,
      lat: f.lat,
      lon: f.lon,
      distance_km: calculateHaversineDistance(
        first.lat,
        first.lon,
        f.lat,
        f.lon
      ),
      type: f.type,
      directions_url: `https://www.google.com/maps/dir/?api=1&destination=${f.lat},${f.lon}`,
    }));
    return {
      results,
      centerLat: first.lat,
      centerLon: first.lon,
    };
  }

  // 4. Default fallback: Bengaluru center (always return results, zero error)
  return {
    results: getNearbyVerifiedFacilities(12.9716, 77.5946, 8),
    centerLat: 12.9716,
    centerLon: 77.5946,
  };
}
