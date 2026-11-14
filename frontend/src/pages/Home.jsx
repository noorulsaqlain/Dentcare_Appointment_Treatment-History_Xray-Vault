import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  CalendarDays,
  ClipboardList,
  Image as ImageIcon,
  Menu,
  ShieldCheck,
  Stethoscope,
  UserRound,
  WalletCards,
  X,
} from 'lucide-react';
import siteContent from '../config/siteContent';

const features = [
  { icon: ImageIcon, title: 'X-Ray Vault', description: 'Imaging kept with the patient record.' },
  { icon: CalendarDays, title: 'Appointments', description: 'Visit details in one clear view.' },
  { icon: ClipboardList, title: 'Patient Records', description: 'Treatment notes stay organized.' },
  { icon: WalletCards, title: 'Billing & Reports', description: 'Invoices and reports, together.' },
];

const navigation = [
  { label: 'Home', href: '#home' },
  { label: 'Features', href: '#features' },
  { label: 'Doctors', href: '#doctors' },
  { label: 'Contact', href: '#contact' },
];

function BrandMark({ compact = false }) {
  return (
    <Link to="/" className="inline-flex min-h-11 items-center gap-2.5" aria-label="DentCare home">
      <span className={`inline-flex items-center justify-center rounded-2xl bg-dental-deep text-white ${compact ? 'h-9 w-9' : 'h-10 w-10'}`}>
        <Stethoscope size={compact ? 19 : 21} strokeWidth={1.8} />
      </span>
      <span className="text-lg font-bold tracking-tight text-dental-deep">{siteContent.organizationName}</span>
    </Link>
  );
}

function ProfileIllustration({ index, alt }) {
  return (
    <div role="img" aria-label={alt} className={`flex h-[220px] w-full items-center justify-center ${index === 1 ? 'bg-dental-primary-soft' : 'bg-dental-sand'}`}>
      <span className="relative flex h-32 w-32 items-center justify-center rounded-full border border-white/80 bg-white/80 text-dental-accent shadow-sm">
        <UserRound size={68} strokeWidth={1.15} aria-hidden="true" />
        <span className="absolute -bottom-1 -right-1 flex h-11 w-11 items-center justify-center rounded-full border-4 border-white bg-dental-primary-100 text-dental-deep">
          <Stethoscope size={18} strokeWidth={1.7} aria-hidden="true" />
        </span>
      </span>
    </div>
  );
}

export default function Home() {
  const [menuOpen, setMenuOpen] = useState(false);

  const closeMenu = () => setMenuOpen(false);

  return (
    <div className="min-h-screen overflow-x-hidden bg-dental-porcelain text-dental-ink">
      <header className="sticky top-0 z-40 border-b border-dental-border/80 bg-white/95 backdrop-blur-xl">
        <nav className="relative mx-auto flex h-[68px] max-w-[1280px] items-center justify-between px-4 sm:px-6 xl:px-8" aria-label="Main navigation">
          <BrandMark />
          <div className="hidden items-center gap-8 text-sm font-medium text-slate-600 md:flex">
            {navigation.map(({ label, href }) => <a key={href} href={href} className="transition-colors hover:text-dental-accent">{label}</a>)}
          </div>
          <div className="flex items-center gap-2">
            <Link to="/login" className="btn-primary min-h-10 px-5">Login <ArrowRight size={15} /></Link>
            <button
              type="button"
              className="icon-button md:hidden"
              aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'}
              aria-expanded={menuOpen}
              aria-controls="mobile-home-navigation"
              onClick={() => setMenuOpen((open) => !open)}
            >
              {menuOpen ? <X size={20} /> : <Menu size={20} />}
            </button>
          </div>
          {menuOpen && (
            <div id="mobile-home-navigation" className="absolute left-0 right-0 top-[calc(100%+1px)] border-b border-dental-border bg-white p-3 shadow-lg md:hidden">
              <div className="mx-auto grid max-w-[1280px] gap-1">
                {navigation.map(({ label, href }) => (
                  <a key={href} href={href} onClick={closeMenu} className="flex min-h-11 items-center rounded-xl px-3 text-sm font-medium text-dental-ink transition-colors hover:bg-dental-primary-soft hover:text-dental-accent">{label}</a>
                ))}
              </div>
            </div>
          )}
        </nav>
      </header>

      <main>
        <section id="home" className="mx-auto max-w-[1280px] px-4 pb-7 pt-4 sm:px-6 sm:pb-9 sm:pt-6 xl:px-8" aria-labelledby="hero-title">
          <div className="relative min-h-[640px] overflow-hidden rounded-[28px] bg-dental-deep sm:min-h-[570px] lg:min-h-[560px]">
            <img
              src="/images/clinic-hero.webp"
              alt="Dentist speaking with a patient in a bright dental clinic"
              width="1600"
              height="1120"
              fetchPriority="high"
              loading="eager"
              decoding="async"
              className="absolute inset-0 h-full w-full object-cover object-[58%_center]"
            />
            <div className="clinic-hero-overlay absolute inset-0" aria-hidden="true" />
            <div className="relative z-10 flex min-h-[640px] flex-col justify-start px-5 pb-36 pt-9 text-white sm:min-h-[570px] sm:px-10 sm:pb-32 sm:pt-12 lg:min-h-[560px] lg:justify-center lg:px-14 lg:pb-36">
              <div className="max-w-[610px] reveal">
                <span className="inline-flex items-center gap-2 rounded-full border border-white/25 bg-white/10 px-3.5 py-2 text-xs font-semibold tracking-wide text-white shadow-sm backdrop-blur-sm">
                  <span className="h-2 w-2 rounded-full bg-teal-200" /> Smart dental care
                </span>
                <h1 id="hero-title" className="mt-5 max-w-[590px] font-display text-[34px] font-normal leading-[1.1] tracking-tight text-white sm:mt-6 sm:text-[48px] xl:text-[54px]">
                  A calmer way to stay connected to your care.
                </h1>
                <p className="mt-4 max-w-[510px] text-[15px] leading-7 text-white/90 sm:text-base">
                  Appointments, records, imaging, and billing in one clear clinic workspace.
                </p>
                <div className="mt-6 flex flex-col gap-3 sm:flex-row">
                  <Link to="/login" className="btn-primary min-h-12 justify-center px-6">Login to DentCare <ArrowRight size={16} /></Link>
                  <a href="#features" className="btn min-h-12 justify-center rounded-full border border-white/75 bg-white/5 px-6 text-white backdrop-blur-sm transition hover:bg-white/15">Learn more <ArrowRight size={16} /></a>
                </div>
              </div>
              <div className="absolute bottom-4 left-4 right-4 grid grid-cols-3 gap-1.5 rounded-2xl border border-white/70 bg-white/95 p-2.5 text-dental-deep shadow-xl backdrop-blur sm:bottom-5 sm:left-8 sm:right-8 sm:gap-2 sm:p-3 lg:left-12 lg:right-12">
                {[
                  [ShieldCheck, 'Digital records'],
                  [ImageIcon, 'Secure X-ray vault'],
                  [CalendarDays, 'Easy scheduling'],
                ].map(([Icon, label]) => (
                  <div key={label} className="flex min-h-[62px] items-center justify-center gap-1.5 rounded-xl px-1 text-center sm:gap-2.5 sm:px-3">
                    <span className="hidden h-9 w-9 shrink-0 items-center justify-center rounded-full bg-dental-primary-soft text-dental-accent sm:flex"><Icon size={17} /></span>
                    <span className="text-[10px] font-semibold leading-4 sm:text-xs">{label}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>

        <section id="features" className="mx-auto max-w-[1280px] px-4 py-8 sm:px-6 sm:py-10 xl:px-8" aria-labelledby="features-title">
          <div className="mb-5 flex flex-col gap-2 sm:mb-6 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="eyebrow">One connected workspace</p>
              <h2 id="features-title" className="mt-1.5 font-display text-[27px] font-normal leading-tight text-dental-deep sm:text-[32px]">The essentials, in one place</h2>
            </div>
            <p className="max-w-md text-sm leading-6 text-dental-slate">Clear tools for the everyday details that support dental care.</p>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {features.map(({ icon: Icon, title, description }) => (
              <article key={title} className="panel surface-hover flex min-h-[138px] items-center gap-4 p-4 sm:p-5">
                <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-dental-primary-soft text-dental-accent"><Icon size={21} strokeWidth={1.8} /></span>
                <span><span className="block text-[15px] font-semibold text-dental-deep">{title}</span><span className="mt-1 block text-xs leading-5 text-dental-slate">{description}</span></span>
                {title === 'X-Ray Vault' && <span className="relative ml-auto h-12 w-12 shrink-0 overflow-hidden rounded-xl border border-dental-border bg-dental-deep"><img src="/images/sample-xray.webp" alt="Illustrative panoramic dental X-ray sample, not a patient record" width="1000" height="630" loading="lazy" decoding="async" className="h-full w-full object-cover" /><span className="absolute bottom-0.5 right-0.5 rounded bg-dental-deep/85 px-1 text-[8px] font-semibold text-white">Sample</span></span>}
              </article>
            ))}
          </div>
        </section>

        <section id="doctors" className="border-y border-dental-border bg-white" aria-labelledby="doctors-title">
          <div className="mx-auto grid max-w-[1280px] gap-7 px-4 py-10 sm:px-6 sm:py-12 lg:grid-cols-[.78fr_1.22fr] lg:items-start xl:px-8">
            <div>
              <p className="eyebrow">Our doctors</p>
              <h2 id="doctors-title" className="mt-1.5 font-display text-[27px] font-normal leading-tight text-dental-deep sm:text-[32px]">Meet your care team</h2>
              <p className="mt-3 text-xs leading-5 text-dental-slate">{siteContent.doctorPlaceholderNotice}</p>
              <div className="mt-5 rounded-2xl bg-dental-sand p-5 sm:p-6">
                <div className="mb-2 flex items-center gap-2 text-dental-deep"><Activity size={17} /><h3 className="text-sm font-semibold">Our approach</h3></div>
                <p className="text-sm leading-6 text-slate-600">{siteContent.clinicApproach}</p>
              </div>
            </div>
            <div className="grid gap-3 sm:grid-cols-3">
              {siteContent.doctors.map((doctor, index) => (
                <article key={`${doctor.name}-${index}`} className="overflow-hidden rounded-2xl border border-dental-border bg-white shadow-sm transition duration-200 hover:-translate-y-1 hover:shadow-card">
                  {doctor.image ? (
                    <img src={doctor.image} alt={doctor.imageAlt} width="1000" height="1200" loading="lazy" decoding="async" className="h-[220px] w-full object-cover object-center" />
                  ) : <ProfileIllustration index={index} alt={doctor.imageAlt} />}
                  <div className="p-4">
                    <p className="text-[10px] font-semibold uppercase tracking-[.12em] text-dental-accent">Placeholder profile</p>
                    <h3 className="mt-1.5 text-sm font-semibold text-dental-deep">{doctor.name}</h3>
                    <p className="mt-1 text-xs font-medium text-dental-slate">{doctor.specialty}</p>
                    <p className="mt-1 text-[11px] text-dental-slate">{doctor.credentials}</p>
                    <p className="mt-2 text-xs leading-5 text-slate-600">{doctor.description}</p>
                  </div>
                </article>
              ))}
            </div>
          </div>
        </section>
      </main>

      <footer id="contact" className="bg-dental-deep text-white">
        <div className="mx-auto grid max-w-[1280px] gap-7 px-4 py-8 sm:grid-cols-2 sm:px-6 lg:grid-cols-[1.3fr_.7fr_1fr] lg:items-start xl:px-8">
          <div>
            <BrandMark compact />
            <p className="mt-2 max-w-sm text-xs leading-5 text-white/70">A connected workspace for thoughtful dental care.</p>
          </div>
          <div>
            <h2 className="text-xs font-semibold uppercase tracking-[.14em] text-white/60">Explore</h2>
            <div className="mt-2 flex flex-wrap gap-x-4 gap-y-2 text-xs text-white/85">
              <a href="#features" className="hover:text-white">Features</a><a href="#doctors" className="hover:text-white">Doctors</a><Link to="/login" className="hover:text-white">Login</Link>
            </div>
          </div>
          <div>
            <h2 className="text-xs font-semibold uppercase tracking-[.14em] text-white/60">Contact</h2>
            <p className="mt-2 text-xs leading-5 text-white/85">{siteContent.contact.address}<br />{siteContent.contact.phone}</p>
          </div>
        </div>
        <div className="border-t border-white/10">
          <p className="mx-auto max-w-[1280px] px-4 py-3 text-[11px] text-white/60 sm:px-6 xl:px-8">© {new Date().getFullYear()} {siteContent.organizationName}</p>
        </div>
      </footer>
    </div>
  );
}
