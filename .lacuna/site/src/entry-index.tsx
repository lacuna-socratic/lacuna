import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { MotionConfig } from "framer-motion";
import "./index.css";
import Home from "./pages/Home";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    {/* Reduced motion: Framer drops transforms and keeps opacity fades. */}
    <MotionConfig reducedMotion="user">
      <Home />
    </MotionConfig>
  </StrictMode>
);
