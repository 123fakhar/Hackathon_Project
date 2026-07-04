import { BrowserRouter, Route, Routes } from 'react-router-dom';
import LandingPage from './pages/LandingPage';
import InvestigationPage from './pages/InvestigationPage';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/investigate" element={<InvestigationPage />} />
      </Routes>
    </BrowserRouter>
  );
}
