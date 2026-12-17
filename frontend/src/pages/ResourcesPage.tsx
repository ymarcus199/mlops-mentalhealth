import React, { useState, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import {
  Sparkles,
  Wind,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  ClipboardCheck,
  BookOpen,
  Apple,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { getResources } from "../api/resources";
import { ResourceItem } from "../api/types";
import { BreathingExercise } from "../components/BreathingExercise";

export const ResourcesPage: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { language } = useAuth();

  const [resources, setResources] = useState<ResourceItem[]>([]);
  const [selectedCategory, setSelectedCategory] = useState<string>("all");
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [showBreathingModal, setShowBreathingModal] = useState(false);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    setIsLoading(true);
    getResources(language)
      .then((data) => setResources(data))
      .catch(() => {})
      .finally(() => setIsLoading(false));
  }, [language]);

  const categories = [
    { id: "all", label: t("resources.filterAll") },
    { id: "breathing", label: t("resources.filterBreathing") },
    { id: "grounding", label: t("resources.filterGrounding") },
    { id: "sleep", label: t("resources.filterSleep") },
    { id: "academic", label: t("resources.filterAcademic") },
    { id: "relationships", label: t("resources.filterRelationships") },
    { id: "professional", label: t("resources.filterProfessional") },
  ];

  const filteredResources =
    selectedCategory === "all"
      ? resources
      : resources.filter((r) =>
          r.category.toLowerCase().includes(selectedCategory.toLowerCase())
        );

  const toggleExpand = (id: string) => {
    setExpandedId((prev) => (prev === id ? null : id));
  };

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <div>
        <h2 className="text-xl sm:text-2xl font-bold text-slate-900 flex items-center gap-2.5">
          <Sparkles className="w-6 h-6 text-brand-600" />
          <span>{t("resources.title")}</span>
        </h2>
        <p className="text-xs sm:text-sm text-slate-500 mt-1">
          {t("resources.subtitle")}
        </p>
      </div>

      {/* Featured Tools: Breathing Exercise + Clinical Screeners in a 3-Column Desktop Grid */}
      <div className="space-y-3">
        <h3 className="text-sm font-bold text-slate-800 flex items-center gap-2">
          <ClipboardCheck className="w-4 h-4 text-emerald-600" />
          <span>{t("resources.assessmentsHeading")}</span>
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* PHQ-9 Card */}
          <div className="bg-gradient-to-br from-blue-50 to-indigo-50/70 border border-blue-200 rounded-3xl p-5 shadow-xs flex flex-col justify-between space-y-4">
            <div>
              <span className="text-[10px] font-bold text-blue-700 bg-blue-100/80 px-2.5 py-0.5 rounded-full border border-blue-200">
                Clinical Screener
              </span>
              <h4 className="font-bold text-slate-900 text-base mt-2">
                {t("resources.phq9CardTitle")}
              </h4>
              <p className="text-xs text-slate-600 mt-1 leading-relaxed">
                {t("resources.phq9CardDesc")}
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate("/screening/phq9")}
              className="w-full py-2.5 px-4 bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs rounded-xl touch-target shadow-xs transition-colors text-center"
            >
              {t("resources.startAssessment")}
            </button>
          </div>

          {/* GAD-7 Card */}
          <div className="bg-gradient-to-br from-teal-50 to-emerald-50/70 border border-teal-200 rounded-3xl p-5 shadow-xs flex flex-col justify-between space-y-4">
            <div>
              <span className="text-[10px] font-bold text-teal-700 bg-teal-100/80 px-2.5 py-0.5 rounded-full border border-teal-200">
                Clinical Screener
              </span>
              <h4 className="font-bold text-slate-900 text-base mt-2">
                {t("resources.gad7CardTitle")}
              </h4>
              <p className="text-xs text-slate-600 mt-1 leading-relaxed">
                {t("resources.gad7CardDesc")}
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate("/screening/gad7")}
              className="w-full py-2.5 px-4 bg-teal-600 hover:bg-teal-700 text-white font-bold text-xs rounded-xl touch-target shadow-xs transition-colors text-center"
            >
              {t("resources.startAssessment")}
            </button>
          </div>

          {/* Interactive Breathing Exercise Card */}
          <div className="bg-gradient-to-br from-amber-50 to-teal-50/60 border border-teal-200 rounded-3xl p-5 shadow-xs flex flex-col justify-between space-y-4">
            <div>
              <span className="text-[10px] font-bold text-teal-700 bg-teal-100/80 px-2.5 py-0.5 rounded-full border border-teal-200">
                Instant Relief
              </span>
              <h4 className="font-bold text-slate-900 text-base mt-2 flex items-center gap-2">
                <Wind className="w-4 h-4 text-teal-600" />
                <span>{t("resources.breathingCardTitle")}</span>
              </h4>
              <p className="text-xs text-slate-600 mt-1 leading-relaxed">
                {t("resources.breathingCardDesc")}
              </p>
            </div>
            <button
              type="button"
              onClick={() => setShowBreathingModal(true)}
              className="w-full py-2.5 px-4 bg-teal-600 hover:bg-teal-700 text-white font-bold text-xs rounded-xl touch-target shadow-xs transition-colors text-center"
            >
              {t("resources.openBreathingTool")}
            </button>
          </div>

          {/* Mood-Based Nutrition & Food Recovery Card */}
          <div className="bg-gradient-to-br from-emerald-50 to-lime-50/60 border border-emerald-200 rounded-3xl p-5 shadow-xs flex flex-col justify-between space-y-4">
            <div>
              <span className="text-[10px] font-bold text-emerald-700 bg-emerald-100/80 px-2.5 py-0.5 rounded-full border border-emerald-200">
                {t("nutrition.quickCardBadge")}
              </span>
              <h4 className="font-bold text-slate-900 text-base mt-2 flex items-center gap-2">
                <Apple className="w-4 h-4 text-emerald-600" />
                <span>{t("nutrition.quickCardTitle")}</span>
              </h4>
              <p className="text-xs text-slate-600 mt-1 leading-relaxed">
                {t("nutrition.quickCardDesc")}
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate("/nutrition")}
              className="w-full py-2.5 px-4 bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs rounded-xl touch-target shadow-xs transition-colors text-center"
            >
              {t("nutrition.openTracker")}
            </button>
          </div>
        </div>
      </div>

      {/* Category Filters Across the Top */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-slate-800 flex items-center gap-2">
            <BookOpen className="w-4 h-4 text-brand-600" />
            <span>Self-Care Guides & Techniques</span>
          </h3>
          <span className="text-xs text-slate-400 font-mono">
            {filteredResources.length} Guides Available
          </span>
        </div>

        <div className="flex flex-wrap gap-2">
          {categories.map((c) => (
            <button
              key={c.id}
              type="button"
              onClick={() => setSelectedCategory(c.id)}
              className={`px-3.5 py-2 text-xs font-semibold rounded-xl transition-all touch-target focus:outline-none focus:ring-2 focus:ring-brand-500 ${
                selectedCategory === c.id
                  ? "bg-brand-600 text-white shadow-xs font-bold"
                  : "bg-white border border-slate-200 text-slate-600 hover:bg-slate-50"
              }`}
            >
              {c.label}
            </button>
          ))}
        </div>
      </div>

      {/* Resource Cards: 3 columns on desktop, 2 on tablet, 1 on mobile */}
      {isLoading ? (
        <div className="text-center py-16 text-slate-400 text-sm">
          {t("common.loading")}
        </div>
      ) : filteredResources.length === 0 ? (
        <div className="bg-slate-50 border border-slate-200 rounded-3xl p-8 text-center text-slate-500 text-xs">
          No resources found for this category.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 items-start">
          {filteredResources.map((item) => {
            const isExpanded = expandedId === item.id;
            return (
              <div
                key={item.id}
                className="bg-white border border-slate-200 hover:border-brand-300 rounded-3xl p-5 shadow-xs transition-all flex flex-col justify-between space-y-3 group"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <span className="text-[10px] uppercase font-bold tracking-wider text-slate-400 bg-slate-100 px-2 py-0.5 rounded-md">
                      {item.category}
                    </span>
                    <button
                      type="button"
                      onClick={() => toggleExpand(item.id)}
                      className="p-1 text-slate-400 hover:text-slate-700 rounded-md touch-target transition-colors"
                      aria-label="Toggle details"
                    >
                      {isExpanded ? (
                        <ChevronUp className="w-4 h-4" />
                      ) : (
                        <ChevronDown className="w-4 h-4" />
                      )}
                    </button>
                  </div>

                  <h4
                    onClick={() => toggleExpand(item.id)}
                    className="font-bold text-slate-900 text-sm sm:text-base mt-2.5 cursor-pointer group-hover:text-brand-600 transition-colors"
                  >
                    {item.title}
                  </h4>

                  <p className="text-xs text-slate-600 mt-1 leading-relaxed">
                    {item.body}
                  </p>
                </div>

                {/* Expanded steps */}
                {isExpanded && item.steps && item.steps.length > 0 && (
                  <div className="pt-3 border-t border-slate-100 space-y-2 text-xs text-slate-700 bg-slate-50/70 p-3 rounded-2xl animate-fadeIn">
                    <span className="font-bold text-[11px] text-slate-800 block">
                      {t("resources.stepsHeading")}
                    </span>
                    <ol className="list-decimal list-inside space-y-1 pl-1 font-medium">
                      {item.steps.map((s, idx) => (
                        <li key={idx} className="leading-relaxed">
                          {s}
                        </li>
                      ))}
                    </ol>
                  </div>
                )}

                {/* External link if available */}
                {item.url && (
                  <a
                    href={item.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 text-xs font-semibold text-brand-600 hover:text-brand-700 hover:underline pt-2 border-t border-slate-100"
                  >
                    <span>{t("resources.externalLink")}</span>
                    <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Centered Roomy Modal for Guided Box Breathing */}
      {showBreathingModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="max-w-xl w-full">
            <BreathingExercise onClose={() => setShowBreathingModal(false)} />
          </div>
        </div>
      )}
    </div>
  );
};
