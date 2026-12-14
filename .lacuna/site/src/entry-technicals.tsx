import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { MotionConfig } from "framer-motion";
import "./index.css";
import Technicals from "./pages/Technicals";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    {/* Reduced motion: Framer drops transforms and keeps opacity fades. */}
    <MotionConfig reducedMotion="user">
      <Technicals />
    </MotionConfig>
  </StrictMode>
);
