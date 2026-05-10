import './index.css';
import Navbar from './components/Navbar';
import Hero from './components/Hero';
import HowItWorks from './components/HowItWorks';
import AISection from './components/AISection';
import Pricing from './components/Pricing';
import Footer from './components/Footer';

const stats = [
  { val: '50K+', lbl: 'Events Delivered' },
  { val: '2M+',  lbl: 'Photos Processed' },
  { val: '98.7%',lbl: 'Match Accuracy' },
  { val: '3.2s', lbl: 'Average Delivery' },
];

export default function App() {
  return (
    <>
      <Navbar />
      <Hero />

      {/* Stats Bar */}
      <div className="stats-bar">
        <div className="stats-in">
          {stats.map(s => (
            <div key={s.lbl} className="stat">
              <div className="stat-val">{s.val}</div>
              <div className="stat-lbl">{s.lbl}</div>
            </div>
          ))}
        </div>
      </div>

      <HowItWorks />
      <AISection />
      <Pricing />
      <Footer />
    </>
  );
}
