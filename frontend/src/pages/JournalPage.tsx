import React, { useState, useEffect } from "react";
import { useTranslation } from "react-i18next";
import {
  BookOpen,
  Lock,
  Plus,
  Trash2,
  Calendar,
  Check,
  AlertCircle,
  FileText,
  PenSquare,
} from "lucide-react";
import { getJournalEntries, createJournalEntry, deleteJournalEntry } from "../api/journal";
import { JournalRead } from "../api/types";

export const JournalPage: React.FC = () => {
  const { t } = useTranslation();

  const [journals, setJournals] = useState<JournalRead[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  useEffect(() => {
    loadJournals();
  }, []);

  const loadJournals = async () => {
    setIsLoading(true);
    try {
      const data = await getJournalEntries();
      setJournals(data);
    } catch {
      setErrorMsg("Failed to load journal entries.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!content.trim()) return;

    setIsSaving(true);
    setErrorMsg(null);
    setSuccessMsg(null);
    try {
      const newEntry = await createJournalEntry({
        title: title.trim() || null,
        content: content.trim(),
      });
      setJournals((prev) => [newEntry, ...prev]);
      setTitle("");
      setContent("");
      setSelectedId(newEntry.id);
      setSuccessMsg("Reflection saved securely.");
      setTimeout(() => setSuccessMsg(null), 3000);
    } catch {
      setErrorMsg("Failed to save entry. Please retry.");
    } finally {
      setIsSaving(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!window.confirm(t("journal.deleteConfirm"))) return;
    try {
      await deleteJournalEntry(id);
      setJournals((prev) => prev.filter((j) => j.id !== id));
      if (selectedId === id) {
        setSelectedId(null);
      }
    } catch {
      setErrorMsg("Failed to delete journal entry.");
    }
  };

  const selectedEntry = journals.find((j) => j.id === selectedId);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h2 className="text-xl sm:text-2xl font-bold text-slate-900 flex items-center gap-2">
          <BookOpen className="w-5 h-5 sm:w-6 sm:h-6 text-brand-600" />
          <span>{t("journal.title")}</span>
        </h2>
        <p className="text-xs sm:text-sm text-slate-500 mt-1">
          {t("journal.subtitle")}
        </p>
      </div>

      {/* SINGLE UNIFIED RESPONSIVE GRID (Mobile: stacked with form on top; Desktop: 2-pane) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Previous Entries List (Mobile: order-2 below form; Desktop: order-1 on left 5 cols) */}
        <div className="order-2 lg:order-1 lg:col-span-5 bg-white border border-slate-200 rounded-3xl p-5 shadow-xs space-y-4 max-h-[calc(100vh-14rem)] flex flex-col">
          <div className="flex items-center justify-between pb-2 border-b border-slate-100 shrink-0">
            <h3 className="text-sm font-bold text-slate-800 flex items-center gap-2">
              <FileText className="w-4 h-4 text-brand-600" />
              <span>Reflections ({journals.length})</span>
            </h3>
            {selectedEntry && (
              <button
                type="button"
                onClick={() => setSelectedId(null)}
                className="inline-flex items-center gap-1 px-3 py-1 bg-brand-50 hover:bg-brand-100 text-brand-700 font-bold text-xs rounded-xl transition-colors touch-target"
              >
                <PenSquare className="w-3.5 h-3.5" />
                <span>Write New</span>
              </button>
            )}
          </div>

          <div className="flex-1 overflow-y-auto space-y-2.5 pr-1">
            {isLoading ? (
              <div className="text-center py-8 text-xs text-slate-400">
                {t("common.loading")}
              </div>
            ) : journals.length === 0 ? (
              <div className="text-center py-10 text-slate-400 space-y-2">
                <BookOpen className="w-8 h-8 mx-auto text-slate-300" />
                <p className="text-xs">{t("journal.emptyState")}</p>
              </div>
            ) : (
              journals.map((j) => {
                const isSelected = selectedId === j.id;
                return (
                  <div
                    key={j.id}
                    onClick={() => setSelectedId(j.id)}
                    className={`p-3.5 rounded-2xl border transition-all cursor-pointer text-left space-y-1.5 ${
                      isSelected
                        ? "bg-brand-50/70 border-brand-400 shadow-2xs"
                        : "bg-slate-50/70 hover:bg-slate-100 border-slate-200/80"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-1">
                      <h4 className="text-xs font-bold text-slate-900 truncate">
                        {j.title || "Untitled Reflection"}
                      </h4>
                      <span className="text-[10px] text-slate-400 shrink-0 font-mono">
                        {new Date(j.created_at).toLocaleDateString(undefined, {
                          month: "short",
                          day: "numeric",
                        })}
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-600 line-clamp-2 leading-relaxed">
                      {j.content}
                    </p>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Form or Reading Pane (Mobile: order-1 on top; Desktop: order-2 on right 7 cols) */}
        <div className="order-1 lg:order-2 lg:col-span-7 bg-white border border-slate-200 rounded-3xl p-5 sm:p-6 shadow-xs min-h-[380px]">
          {selectedEntry ? (
            /* Selected Entry View */
            <div className="space-y-6">
              <div className="flex items-start justify-between gap-3 pb-4 border-b border-slate-100">
                <div className="space-y-1">
                  <span className="inline-flex items-center gap-1 text-[11px] font-medium text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-md border border-emerald-200">
                    <Lock className="w-3 h-3 text-emerald-600" />
                    {t("journal.privacyBadge")}
                  </span>
                  <h3 className="text-xl font-extrabold text-slate-900 pt-1">
                    {selectedEntry.title || "Untitled Reflection"}
                  </h3>
                  <div className="flex items-center gap-1.5 text-xs text-slate-400 pt-0.5">
                    <Calendar className="w-3.5 h-3.5 text-slate-400" />
                    <span>
                      {new Date(selectedEntry.created_at).toLocaleDateString(undefined, {
                        weekday: "long",
                        year: "numeric",
                        month: "long",
                        day: "numeric",
                        hour: "2-digit",
                        minute: "2-digit",
                      })}
                    </span>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleDelete(selectedEntry.id)}
                    className="p-2 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-xl transition-colors touch-target"
                    title={t("common.delete")}
                    aria-label={t("common.delete")}
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => setSelectedId(null)}
                    className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-bold rounded-xl transition-colors touch-target"
                  >
                    Write New
                  </button>
                </div>
              </div>

              <div className="text-sm text-slate-800 leading-relaxed whitespace-pre-wrap font-normal">
                {selectedEntry.content}
              </div>
            </div>
          ) : (
            /* Single New Entry Editor */
            <form onSubmit={handleSave} className="space-y-4">
              <div className="flex items-center justify-between pb-2 border-b border-slate-100">
                <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                  <PenSquare className="w-4 h-4 text-brand-600" />
                  <span>{t("journal.writeTitle")}</span>
                </h3>
                <span className="inline-flex items-center gap-1 text-[11px] font-medium text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-md border border-emerald-200">
                  <Lock className="w-3 h-3 text-emerald-600" />
                  {t("journal.privacyBadge")}
                </span>
              </div>

              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder={t("journal.titlePlaceholder")}
                maxLength={255}
                className="w-full px-4 py-2.5 text-sm border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 placeholder-slate-400 font-semibold"
              />

              <textarea
                value={content}
                onChange={(e) => setContent(e.target.value)}
                placeholder={t("journal.contentPlaceholder")}
                required
                rows={8}
                maxLength={10000}
                className="w-full px-4 py-3 text-sm border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 placeholder-slate-400 resize-y leading-relaxed font-normal"
              />

              {errorMsg && (
                <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-xl flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{errorMsg}</span>
                </div>
              )}

              {successMsg && (
                <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs rounded-xl flex items-center gap-2">
                  <Check className="w-4 h-4 shrink-0" />
                  <span>{successMsg}</span>
                </div>
              )}

              <div className="flex justify-between items-center pt-2">
                <span className="text-xs text-slate-400 font-mono">
                  {content.length}/10000
                </span>
                <button
                  type="submit"
                  disabled={isSaving || !content.trim()}
                  className="inline-flex items-center gap-1.5 px-6 py-2.5 bg-brand-600 hover:bg-brand-700 text-white font-bold text-xs rounded-xl touch-target shadow-xs disabled:opacity-40 transition-all"
                >
                  <Plus className="w-4 h-4" />
                  <span>{isSaving ? t("common.loading") : t("journal.saveEntry")}</span>
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
};
