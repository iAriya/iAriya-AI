# iAriya AI — Landing Page PRD

## Original problem statement
Build a landing page for **iAriya AI**, an AI agency that builds AI Assistants & Workflow Automations for UK Small Businesses and Solo Entrepreneurs (Plumbers, Electricians, Glaziers, Carpenters, Builders, Gas Engineers, Roofers, Painters & Decorators, Landscapers, Fumigators, Mobile Haircare, Massage Therapists, Domestic Cleaners, etc.). Contact email: **eventinfo@iariya.com**.

## User choices (confirmed)
- Real emails via **Resend** (key provided)
- Design vibe: **Playful & vibrant** (Neo-brutalist light, brand colours from logo)
- All standard sections included (Hero/Services/Who We Help/How It Works/Case Studies/Testimonials/Pricing/FAQ/Contact)
- AI chat demo widget using **GPT-5.2** via Emergent Universal LLM key
- Region: **UK-focused tone & spelling**

## User personas
- **Solo trader** (e.g. plumber, gas engineer) who misses calls during jobs
- **Mobile service pro** (haircare, massage therapy) juggling bookings & travel
- **Small team owner-operator** (cleaning, landscaping, painting) drowning in admin

## Architecture
- **Frontend**: React 19 + Tailwind + Shadcn UI (Accordion, Sonner toast). Fonts: Cabinet Grotesk + Figtree. Animations: framer-motion. Marquee: react-fast-marquee. Single-page composition in `/app/frontend/src/App.js`, sectioned components in `/app/frontend/src/components/`.
- **Backend**: FastAPI on `/api`. MongoDB via Motor. Resend for email (sandbox mode pending domain verification). emergentintegrations LlmChat with OpenAI gpt-5.2 for chat widget.
- **Endpoints**:
  - `GET /api/health`
  - `POST /api/contact` — saves submission + emails eventinfo@iariya.com via Resend
  - `GET /api/contact` — list submissions
  - `POST /api/chat` — multi-turn chat with session persistence in `chat_sessions` collection

## What's been implemented (2026-05-19)
- Nav with sticky logo + 5 anchor links + CTA
- Hero with confetti background, animated headlines, 3D playful illustration, floating sticker cards
- Services bento grid (6 items) — AI Assistants, Workflow Automation, Voice Agents, CRM, Lead Capture, Booking
- Who We Help — full 13-trade marquee + 4-photo gallery
- 4-step How It Works
- Case Studies (4 UK trade stories with ROI metrics)
- Testimonials grid (4 quotes, playful tilt)
- 3-tier Pricing (Starter £395, Grow £795, Scale from £1,795)
- FAQ accordion (7 questions)
- Contact form (Name, Email, Trade dropdown, Message) → Resend + Mongo
- Footer with email link
- Floating AI Chat Widget (bottom-right) powered by GPT-5.2

## Known limitations
- Resend API key is in **sandbox mode** — emails can only be delivered to the account owner's verified email (`tech@esus-ic.com`). All submissions are still stored in MongoDB and retrievable via `GET /api/contact`. To enable delivery to **eventinfo@iariya.com**: verify a domain at https://resend.com/domains and update `SENDER_EMAIL` in `/app/backend/.env` to use that domain.

## Backlog (P1)
- Verify iariya.com domain on Resend so contact form emails deliver to the inbox
- Add Calendly / Cal.com embed for direct booking
- Add a 'Built by tradespeople for tradespeople' video testimonial slot

## Backlog (P2)
- Multi-language (English UK / English US toggle)
- Light analytics dashboard for submissions
- A/B test the hero headline (current: "Win back your evenings…")
- SEO blog section with UK trades-specific guides

## Next tasks
1. Verify domain in Resend → update SENDER_EMAIL → re-test email delivery
2. Decide if pricing page should be a separate route with detailed comparison
