import React, { useEffect, useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Gift, Mail, X, Loader2, PartyPopper, Flame } from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const STORAGE_KEY = "iariya_exit_intent_seen";

export const ExitIntent = () => {
  const [open, setOpen] = useState(false);
  const [armed, setArmed] = useState(false);
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);

  // Arm after a brief dwell so it never fires on accidental mouse-out at load
  useEffect(() => {
    try {
      if (sessionStorage.getItem(STORAGE_KEY) === "1") return;
    } catch {
      /* noop */
    }

    // Skip on touch / small screens — exit-intent via mouseleave is unreliable on mobile
    const isDesktop =
      typeof window !== "undefined" &&
      window.matchMedia("(min-width: 1024px) and (pointer: fine)").matches;
    if (!isDesktop) return;

    const armTimer = setTimeout(() => setArmed(true), 8000); // 8s dwell
    return () => clearTimeout(armTimer);
  }, []);

  useEffect(() => {
    if (!armed) return;

    const onMouseOut = (e) => {
      // Fire when the pointer leaves through the TOP of the viewport
      if (e.clientY > 8) return;
      if (e.relatedTarget || e.toElement) return;
      if (open) return;
      try {
        sessionStorage.setItem(STORAGE_KEY, "1");
      } catch {
        /* noop */
      }
      setOpen(true);
      try {
        if (window.posthog && typeof window.posthog.capture === "function") {
          window.posthog.capture("exit_intent_shown", {});
        }
      } catch {
        /* noop */
      }
    };

    document.addEventListener("mouseout", onMouseOut);
    return () => document.removeEventListener("mouseout", onMouseOut);
  }, [armed, open]);

  // ESC to close
  useEffect(() => {
    const onKey = (e) => {
      if (e.key === "Escape") setOpen(false);
    };
    if (open) window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  const submit = async (e) => {
    e.preventDefault();
    if (!email) return;
    setBusy(true);
    try {
      await axios.post(`${API}/reminder`, { email, source: "exit_intent" });
      setSent(true);
      toast.success("Sent! Check your inbox in a minute or two.");
      try {
        if (window.posthog && typeof window.posthog.capture === "function") {
          window.posthog.capture("exit_intent_reminder_captured", {});
        }
        window.dataLayer = window.dataLayer || [];
        window.dataLayer.push({ event: "exit_intent_reminder_captured" });
      } catch {
        /* noop */
      }
    } catch (err) {
      toast.error(
        err?.response?.data?.detail || "Couldn't send right now. Try again?",
      );
    } finally {
      setBusy(false);
    }
  };

  if (!open) return null;

  return (
    <div
      data-testid="exit-intent-overlay"
      role="dialog"
      aria-modal="true"
      className="fixed inset-0 z-[80] flex items-center justify-center px-4 py-8"
    >
      {/* Backdrop */}
      <button
        aria-label="Close"
        onClick={() => setOpen(false)}
        className="absolute inset-0 bg-black/55 backdrop-blur-sm"
        data-testid="exit-intent-backdrop"
      />

      {/* Modal */}
      <div
        data-testid="exit-intent-modal"
        className="relative w-full max-w-lg bg-white text-ink border-2 border-ink rounded-3xl shadow-brutal-lg p-8 sm:p-10 pop-in"
      >
        <button
          onClick={() => setOpen(false)}
          aria-label="Close"
          data-testid="exit-intent-close"
          className="absolute top-3 right-3 h-9 w-9 rounded-full border-2 border-ink hover:bg-[var(--yellow)] flex items-center justify-center"
        >
          <X size={16} />
        </button>

        {!sent ? (
          <>
            <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-[var(--yellow)] border-2 border-ink rounded-full text-xs font-black uppercase tracking-widest shadow-brutal tilt-left">
              <Flame size={14} className="text-[var(--pink)]" /> Wait — don't go
              yet
            </div>

            <h3
              className="font-display mt-5 text-3xl sm:text-4xl font-black tracking-tight leading-tight"
              data-testid="exit-intent-heading"
            >
              Want us to{" "}
              <span className="text-[var(--pink)]">save your offer?</span>
            </h3>

            <p className="mt-3 text-stone-700 leading-relaxed">
              Pop your email below and we'll send you the launch deal —{" "}
              <strong>half price</strong> setup + monthly, plus the{" "}
              <strong>first month free</strong> — so you can think it over and
              claim it whenever you're ready.
            </p>

            <form onSubmit={submit} className="mt-6 space-y-3">
              <div className="relative">
                <Mail
                  size={18}
                  className="absolute left-3 top-1/2 -translate-y-1/2 text-stone-500"
                />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  data-testid="exit-intent-email"
                  placeholder="you@yourbusiness.co.uk"
                  className="w-full border-2 border-ink rounded-xl pl-10 pr-4 py-3 bg-[var(--paper)] focus:outline-none focus:bg-[var(--yellow)]/30 font-medium"
                  autoFocus
                />
              </div>

              <button
                type="submit"
                disabled={busy || !email}
                data-testid="exit-intent-submit"
                className="btn-ink w-full inline-flex items-center justify-center gap-2 bg-[var(--pink)] text-white px-5 py-3 disabled:opacity-60"
              >
                {busy ? (
                  <>
                    <Loader2 size={18} className="animate-spin" /> Sending…
                  </>
                ) : (
                  <>
                    <Gift size={18} /> Send my launch offer
                  </>
                )}
              </button>
            </form>

            <p className="mt-4 text-xs text-stone-500 text-center">
              One email. No spam. Unsubscribe anytime.
            </p>
          </>
        ) : (
          <div className="text-center py-2" data-testid="exit-intent-success">
            <div className="mx-auto h-16 w-16 rounded-full bg-[var(--yellow)] border-2 border-ink flex items-center justify-center shadow-brutal">
              <PartyPopper size={28} />
            </div>
            <h3 className="font-display mt-5 text-3xl font-black tracking-tight">
              On its way!
            </h3>
            <p className="mt-3 text-stone-700">
              Check <strong>{email}</strong> in a minute or two. We've saved the
              half-price + first-month-free deal for you — claim it whenever
              suits.
            </p>
            <button
              onClick={() => setOpen(false)}
              data-testid="exit-intent-dismiss-after"
              className="btn-ink mt-7 inline-flex items-center justify-center gap-2 bg-ink text-white px-5 py-3"
            >
              Got it
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
