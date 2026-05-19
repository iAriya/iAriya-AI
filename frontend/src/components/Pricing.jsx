import React from "react";
import { Check, Star } from "lucide-react";

const tiers = [
  {
    name: "Starter",
    price: "£395",
    cadence: "/month",
    setup: "£0 setup",
    blurb: "A clever AI assistant for your most painful task. Live in 7 days.",
    features: [
      "1 AI assistant (chat or WhatsApp)",
      "Calendar & email integration",
      "30 min monthly tweaks",
      "Email support",
    ],
    bg: "bg-white text-ink",
    cta: "bg-ink text-white",
    badge: null,
    testid: "pricing-starter",
  },
  {
    name: "Grow",
    price: "£795",
    cadence: "/month",
    setup: "£295 setup",
    blurb: "The sweet spot. Voice + chat + automations that talk to each other.",
    features: [
      "Voice agent + chat assistant",
      "CRM / Sheets integration",
      "Lead-capture funnels",
      "2 hrs monthly optimisation",
      "Priority WhatsApp support",
    ],
    bg: "bg-[var(--pink)] text-white",
    cta: "bg-white text-ink",
    badge: "Most popular",
    testid: "pricing-grow",
  },
  {
    name: "Scale",
    price: "From £1,795",
    cadence: "/month",
    setup: "Bespoke",
    blurb: "Multi-site, multi-channel ops. We embed with your team.",
    features: [
      "Unlimited AI assistants",
      "Custom integrations (n8n, Zapier, API)",
      "Dedicated automation engineer",
      "Quarterly strategy reviews",
      "SLA-backed uptime",
    ],
    bg: "bg-[var(--blue)] text-white",
    cta: "bg-[var(--yellow)] text-ink",
    badge: null,
    testid: "pricing-scale",
  },
];

export const Pricing = () => {
  return (
    <section
      id="pricing"
      data-testid="pricing-section"
      className="border-b-2 border-ink py-24 lg:py-32 bg-[var(--cream)]"
    >
      <div className="max-w-7xl mx-auto px-5 lg:px-8">
        <div className="text-center max-w-3xl mx-auto">
          <p className="uppercase text-sm font-bold tracking-[0.25em] text-[var(--blue)]">
            Pricing
          </p>
          <h2 className="font-display mt-3 text-4xl sm:text-5xl lg:text-6xl font-black tracking-tight">
            Honest pricing. <br />
            <span className="text-[var(--pink)]">No nonsense.</span>
          </h2>
          <p className="mt-5 text-lg text-stone-700">
            All packages include a 30-day money-back guarantee. Cancel any time
            after the first month — no contract handcuffs.
          </p>
        </div>

        <div className="mt-14 grid grid-cols-1 md:grid-cols-3 gap-6">
          {tiers.map((t) => (
            <div
              key={t.name}
              data-testid={t.testid}
              className={`relative border-2 border-ink rounded-3xl p-7 shadow-brutal-hover shadow-brutal ${t.bg} flex flex-col`}
            >
              {t.badge && (
                <div className="absolute -top-4 left-1/2 -translate-x-1/2 bg-[var(--yellow)] text-ink border-2 border-ink rounded-full px-4 py-1 text-xs font-black uppercase tracking-wider flex items-center gap-1.5">
                  <Star size={12} className="fill-current" /> {t.badge}
                </div>
              )}
              <h3 className="font-display text-3xl font-black">{t.name}</h3>
              <p
                className={`mt-2 ${t.bg.includes("text-white") ? "text-white/90" : "text-stone-700"}`}
              >
                {t.blurb}
              </p>
              <div className="mt-6 flex items-baseline gap-2">
                <span className="font-display text-5xl font-black">
                  {t.price}
                </span>
                <span
                  className={`text-sm font-semibold ${t.bg.includes("text-white") ? "text-white/80" : "text-stone-600"}`}
                >
                  {t.cadence}
                </span>
              </div>
              <p
                className={`text-sm font-semibold ${t.bg.includes("text-white") ? "text-white/80" : "text-stone-600"}`}
              >
                {t.setup}
              </p>

              <ul className="mt-6 space-y-3 flex-1">
                {t.features.map((f) => (
                  <li key={f} className="flex items-start gap-2">
                    <Check
                      size={18}
                      className="mt-0.5 shrink-0"
                      strokeWidth={3}
                    />
                    <span>{f}</span>
                  </li>
                ))}
              </ul>

              <a
                href="#contact"
                data-testid={`${t.testid}-cta`}
                className={`btn-ink mt-8 inline-flex items-center justify-center px-5 py-3 ${t.cta}`}
              >
                Book a chat
              </a>
            </div>
          ))}
        </div>

        <p className="text-center mt-10 text-stone-700">
          Prefer a one-off project? We do those too — get in touch for a fixed
          quote.
        </p>
      </div>
    </section>
  );
};
