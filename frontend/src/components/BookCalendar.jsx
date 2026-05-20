import React, { useEffect, useRef, useState } from "react";
import { CalendarClock, Sparkles } from "lucide-react";

const CALENDLY_URL = "https://calendly.com/iariya-ai";

export const BookCalendar = () => {
  const containerRef = useRef(null);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    // Inject Calendly widget script once
    const SCRIPT_ID = "calendly-widget-script";
    const STYLE_ID = "calendly-widget-style";

    if (!document.getElementById(STYLE_ID)) {
      const link = document.createElement("link");
      link.id = STYLE_ID;
      link.rel = "stylesheet";
      link.href = "https://assets.calendly.com/assets/external/widget.css";
      document.head.appendChild(link);
    }

    const initWidget = () => {
      if (window.Calendly && containerRef.current) {
        // Clear any previous embed (StrictMode double-invoke safety)
        containerRef.current.innerHTML = "";
        window.Calendly.initInlineWidget({
          url: `${CALENDLY_URL}?hide_event_type_details=0&hide_gdpr_banner=1&primary_color=d6469b&text_color=1c1917&background_color=ffffff`,
          parentElement: containerRef.current,
        });
        setLoaded(true);
      }
    };

    const existing = document.getElementById(SCRIPT_ID);
    if (existing) {
      initWidget();
      return;
    }

    const script = document.createElement("script");
    script.id = SCRIPT_ID;
    script.src = "https://assets.calendly.com/assets/external/widget.js";
    script.async = true;
    script.onload = initWidget;
    document.body.appendChild(script);
  }, []);

  return (
    <section
      id="book"
      data-testid="book-section"
      className="border-b-2 border-ink py-24 lg:py-32 bg-[var(--cream)] relative overflow-hidden"
    >
      <div className="absolute inset-0 confetti-bg opacity-[0.14] pointer-events-none" />

      <div className="relative max-w-7xl mx-auto px-5 lg:px-8">
        <div className="text-center max-w-3xl mx-auto">
          <p
            className="uppercase text-sm font-bold tracking-[0.25em] text-[var(--pink)] inline-flex items-center gap-2"
            data-testid="book-eyebrow"
          >
            <Sparkles size={14} /> Book your slot
          </p>
          <h2
            className="font-display mt-3 text-4xl sm:text-5xl lg:text-6xl font-black tracking-tight"
            data-testid="book-heading"
          >
            Pick a time that <span className="text-[var(--blue)]">suits you.</span>
          </h2>
          <p className="mt-5 text-lg text-stone-700">
            30 minutes. No prep needed. Bring your biggest time-suck and we'll
            sketch a fix on the call. If we're not a fit, we'll point you to
            someone who is.
          </p>
        </div>

        {/* Sticker bar */}
        <div className="mt-10 flex flex-wrap justify-center gap-3">
          <span className="inline-flex items-center gap-2 px-4 py-2 bg-white border-2 border-ink rounded-full font-bold shadow-brutal text-sm">
            <CalendarClock size={16} className="text-[var(--pink)]" /> 30-min
            video call
          </span>
          <span className="inline-flex items-center gap-2 px-4 py-2 bg-[var(--yellow)] border-2 border-ink rounded-full font-bold shadow-brutal text-sm">
            Free, no obligation
          </span>
          <span className="inline-flex items-center gap-2 px-4 py-2 bg-[var(--blue)] text-white border-2 border-ink rounded-full font-bold shadow-brutal text-sm">
            Get a tailored plan
          </span>
        </div>

        {/* Calendar embed */}
        <div className="mt-12 mx-auto max-w-4xl">
          <div className="bg-white border-2 border-ink rounded-3xl shadow-brutal-lg overflow-hidden">
            <div
              ref={containerRef}
              data-testid="calendly-embed"
              className="w-full"
              style={{ minHeight: "720px" }}
            />
            {!loaded && (
              <div className="p-10 text-center text-stone-600 font-semibold">
                Loading the calendar…
              </div>
            )}
          </div>
          <p className="text-center mt-6 text-stone-700">
            Prefer email?{" "}
            <a
              href="mailto:eventinfo@iariya.com"
              className="font-bold text-[var(--pink)] underline underline-offset-4"
              data-testid="book-fallback-email"
            >
              eventinfo@iariya.com
            </a>
          </p>
        </div>
      </div>
    </section>
  );
};
