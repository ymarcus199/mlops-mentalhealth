export interface TokenResponse {
  access_token: string;
  token_type: string;
  user_id: string;
  is_guest: boolean;
}

export interface UserRead {
  id: string;
  email: string | null;
  is_guest: boolean;
  language: "en" | "hi" | "kn";
  consent_at: string | null;
  created_at: string;
}

export interface UserUpdate {
  language?: "en" | "hi" | "kn";
  consent_at?: string;
}

export interface ChatMessageRead {
  id: string;
  session_id: string;
  role: "user" | "assistant";
  content: string;
  language: string;
  distress_level: string | null;
  emotions: string[];
  crisis_flag: boolean;
  created_at: string;
}

export interface SuggestedResource {
  id: string;
  title: string;
  category: string;
  url?: string;
}

export interface ChatResponse {
  reply: string;
  session_id: string;
  language: string;
  distress_level: string | null;
  emotions: string[];
  crisis: boolean;
  sos: Record<string, unknown> | null;
  suggested_resources: SuggestedResource[];
  suggest_mood_entry: boolean;
}

export interface MoodCreate {
  score: number; // 1-5
  emotion_tags: string[];
  note?: string | null;
  source?: "manual" | "chat";
}

export interface MoodRead {
  id: string;
  score: number;
  emotion_tags: string[];
  note: string | null;
  source: string;
  created_at: string;
}

export interface MoodSummary {
  weekly_average: number | null;
  total_entries: number;
  best_day: string | null;
  worst_day: string | null;
  trend: "up" | "down" | "stable" | null;
  current_streak: number;
  insights: string[];
}

export interface JournalCreate {
  title?: string | null;
  content: string;
}

export interface JournalRead {
  id: string;
  title: string | null;
  content: string;
  created_at: string;
}

export interface ScreeningOption {
  text?: string;
  label?: string;
  score: number;
}

export interface ScreeningQuestion {
  index: number;
  text: string;
  options: ScreeningOption[];
}

export interface ScreeningQuestionnaire {
  type: "phq9" | "gad7";
  title: string;
  description: string;
  questions: ScreeningQuestion[];
  needs_native_review: boolean;
}

export interface ScreeningResultRead {
  id: string;
  type: "phq9" | "gad7";
  answers: number[];
  total: number;
  severity_label: string;
  item9_flag: boolean;
  interpretation: string;
  next_steps: string[];
  sos: Record<string, unknown> | null;
  created_at: string;
}

export interface ResourceItem {
  id: string;
  category: string;
  title: string;
  body: string;
  steps: string[] | null;
  url: string | null;
}

export interface HelplineItem {
  name: string;
  number: string;
  tel_link: string;
  hours: string;
  languages: string;
  description: string;
  last_verified?: string | null;
}

export interface HospitalResult {
  name: string;
  address: string | null;
  phone: string | null;
  lat: float;
  lon: float;
  distance_km: number;
  type: "hospital" | "psychiatric";
  directions_url: string;
}

export type float = number;

export interface HospitalSearchResponse {
  results: HospitalResult[];
  count: number;
  hint: string | null;
  message?: string | null;
}

export interface GeocodeResult {
  name: string;
  lat: number;
  lon: number;
}

export interface GeocodeResponse {
  results: GeocodeResult[];
  count: number;
  hint: string | null;
  message?: string | null;
}

export type NutritionMood = "stressed" | "low" | "anxious" | "tired";

export interface NutritionFoodItem {
  id: string;
  name: string;
  category: string;
  category_label: string;
  nutrients: string;
  benefit: string;
  student_tip: string;
  mood: NutritionMood;
  emoji: string;
}

export interface NutritionRecommendationsResponse {
  mood: NutritionMood;
  mood_label: string;
  lang: string;
  items: NutritionFoodItem[];
  disclaimer: string;
}

export interface NutritionLogCreate {
  food_id?: string | null;
  food_name: string;
  category: string;
  mood_context: string;
  note?: string | null;
  lang?: string;
  tz_offset_minutes?: number;
}

export interface NutritionLogRead {
  id: string;
  food_id: string | null;
  food_name: string;
  category: string;
  mood_context: string;
  benefit_summary: string;
  note: string | null;
  created_at: string;
}

export interface NutritionLogCreateResponse extends NutritionLogRead {
  recovery_feedback: string;
  today_count: number;
}

export interface NutritionLogsListResponse {
  logs: NutritionLogRead[];
  today_count: number;
  total_count: number;
  summary_message: string;
}

