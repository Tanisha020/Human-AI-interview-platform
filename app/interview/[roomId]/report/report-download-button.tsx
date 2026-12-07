"use client";

export default function ReportDownloadButton() {
  return (
    <button
      type="button"
      onClick={() => window.print()}
      className="rounded-xl bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400 focus:outline-none focus:ring-2 focus:ring-cyan-300 focus:ring-offset-2 focus:ring-offset-[#05080d]"
    >
      Download PDF
    </button>
  );
}
