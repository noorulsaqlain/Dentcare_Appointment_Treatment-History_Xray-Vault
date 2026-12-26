import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowDown, ArrowRight, CircleDot, Layers3, MapPin, Menu, MessageCircle, Smile, Sparkles, Stethoscope, Wrench, X } from 'lucide-react';
import siteContent from '../config/siteContent';
import './home.css';

const navigation = [
  ['Services', '#services'], ['Care team', '#doctor'], ['How it works', '#care'], ['Contact', '#contact'],
];
const featureIcons = [Smile, CircleDot, Layers3, Stethoscope, Wrench, Sparkles];
const steps = [
  ['Sign in', 'Open your DentCare patient account.'],
  ['Manage appointments', 'View upcoming visits and manage your bookings.'],
  ['Review your records', 'Access your treatment history, X-rays and invoices.'],
];

function Brand() {
  return <Link to="/" className="landing-brand" aria-label="DentCare home">
    <img src="/images/dentcare-mark.svg" alt="" width="49" height="49" />
    <span>{siteContent.organizationName}</span>
  </Link>;
}

function AcademicCredits() {
  return <div className="landing-institutions" aria-label="Academic institutions">
    <div className="landing-wrap landing-institution-logos">
      <div className="landing-institution"><img src="/images/ptut-logo.png" alt="" width="62" height="62" /><span><strong>PTUT</strong><small>Punjab Tianjin University of Technology</small></span></div>
      <div className="landing-institution"><img src="/images/astc-logo.png" alt="" width="74" height="62" /><span><strong>ASTC</strong><small>Academic Support &amp; Training Center</small></span></div>
    </div>
  </div>;
}

export default function Home() {
  const [menuOpen, setMenuOpen] = useState(false);
  const contact = siteContent.contact;
  return <div className="landing">
    <a href="#main-content" className="landing-skip">Skip to content</a>
    <header className="landing-header">
      <nav className="landing-nav landing-wrap" aria-label="Main navigation">
        <Brand />
        <div className="landing-nav-links">
          {navigation.map(([label, href]) => <a key={href} href={href}>{label}</a>)}
        </div>
        <div className="landing-nav-actions">
          <Link to="/login" className="landing-nav-login">Sign in <ArrowRight size={16} /></Link>
          <button type="button" className="landing-menu-button" aria-label={menuOpen ? 'Close menu' : 'Open menu'} aria-expanded={menuOpen} aria-controls="landing-mobile-nav" onClick={() => setMenuOpen(!menuOpen)}>{menuOpen ? <X size={22} /> : <Menu size={22} />}</button>
        </div>
        {menuOpen && <div id="landing-mobile-nav" className="landing-mobile-nav">
          {navigation.map(([label, href]) => <a key={href} href={href} onClick={() => setMenuOpen(false)}>{label}</a>)}
        </div>}
      </nav>
    </header>

    <main id="main-content">
      <section className="landing-hero landing-wrap" aria-labelledby="landing-title">
        <div className="landing-hero-panel">
          <div className="landing-hero-image" aria-hidden="true" />
          <div className="landing-hero-content">
            <h1 id="landing-title"><span>Dental consultations</span><span>and treatment in</span><em>Wapda Town.</em></h1>
            <p className="landing-hero-copy">Visit Dr. Ayesha Irfan Sethi at Ayesha Dental Care, Lahore.</p>
            <div className="landing-hero-actions">
              <Link to="/my-appointments" className="landing-button landing-button-light">Book an appointment <ArrowRight size={18} /></Link>
              <a href="#services" className="landing-button landing-button-outline">Explore services <ArrowDown size={17} /></a>
            </div>
          </div>
        </div>
      </section>

      <section id="services" className="landing-section landing-wrap" aria-labelledby="services-title">
        <div className="landing-section-heading">
          <h2 id="services-title">Dental services</h2>
        </div>
        <div className="landing-service-grid">
          {siteContent.services.map((service, index) => {
            const Icon = featureIcons[index % featureIcons.length];
            return <article className="landing-service" key={service.name}>
              <span className="landing-service-icon"><Icon size={24} strokeWidth={1.7} /></span>
              <h3>{service.name}</h3><p>{service.description}</p>
            </article>;
          })}
        </div>
      </section>

      <section id="doctor" className="landing-team" aria-labelledby="doctor-title">
        <div className="landing-wrap landing-team-grid">
          <div className="landing-portrait">
            <img src={siteContent.doctorProfile.photo} alt={siteContent.doctorProfile.name} width="405" height="397" loading="lazy" decoding="async" />
          </div>
          <div className="landing-team-copy">
            <p className="landing-eyebrow">Dentist</p>
            <h2 id="doctor-title">{siteContent.doctorProfile.name}</h2>
              <p className="landing-credentials">{siteContent.doctorProfile.qualifications}</p>
            <p>{siteContent.doctorProfile.bio}</p>
            <Link to="/my-appointments" className="landing-button landing-button-dark">Plan a visit <ArrowRight size={17} /></Link>
          </div>
        </div>
      </section>

      <section id="care" className="landing-section landing-wrap" aria-labelledby="care-title">
        <div className="landing-section-heading"><h2 id="care-title">Using the patient portal</h2></div>
        <div className="landing-steps">
          {steps.map(([title, description]) => <article key={title}><h3>{title}</h3><p>{description}</p></article>)}
        </div>
      </section>

      <AcademicCredits />
      <section className="landing-contact" id="contact" aria-labelledby="contact-title">
        <div className="landing-wrap landing-contact-inner">
          <div><p className="landing-eyebrow">Get in touch</p><h2 id="contact-title">Ready for your next visit?</h2>
            <p className="landing-contact-name">{siteContent.clinicName}</p>
            <p>Send a WhatsApp text to request a clinic appointment.</p>
            <p className="landing-address"><MapPin size={16} />{contact?.address}</p>
            {contact?.email && <a href={`mailto:${contact.email}`}>{contact.email}</a>}
          </div>
          <a href={contact?.whatsapp} target="_blank" rel="noreferrer" className="landing-button landing-button-dark"><MessageCircle size={18} /> WhatsApp {contact?.phone}</a>
        </div>
      </section>
    </main>

    <footer className="landing-footer">
      <div className="landing-wrap">
        <div className="landing-footer-top"><Brand /><div className="landing-footer-links">
          {navigation.map(([label, href]) => <a key={href} href={href}>{label}</a>)}<Link to="/login">Sign in</Link><Link to="/register">Create account</Link>
        </div></div>
        <div className="landing-copyright">© {new Date().getFullYear()} {siteContent.organizationName}</div>
      </div>
    </footer>
  </div>;
}
