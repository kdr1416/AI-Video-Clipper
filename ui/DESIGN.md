# Design System Specification: High-End AI Video Editorial

## 1. Overview & Creative North Star: "The Cinematic Void"
This design system is built to evoke the feeling of a high-end production suite. The Creative North Star is **"The Cinematic Void"**—an aesthetic that treats the interface not as a software tool, but as a light-table where content is the protagonist. 

We move beyond "standard dashboarding" by prioritizing **negative space, tonal depth, and atmospheric lighting**. By utilizing a sophisticated layering system instead of traditional borders, we create a layout that feels fluid and organic. This is an "Editorial" approach to AI: authoritative, sleek, and intentionally minimalist.

---

## 2. Colors & Surface Philosophy
The palette is rooted in a deep, nocturnal base (`#0b1326`), allowing our neon accents to pierce through the "void" with intent.

### The "No-Line" Rule
**Explicit Instruction:** Designers are prohibited from using 1px solid borders to define layout sections.
*   **Separation through Tone:** Distinguish the Sidebar from the Main Stage by shifting from `surface` to `surface-container-low`. 
*   **Separation through Space:** Use the Spacing Scale (specifically `12` and `16`) to create "breathing rooms" that naturally group content.

### Surface Hierarchy & Nesting
Depth is achieved through a tiered "Atmospheric Stack." Each tier represents a layer of frosted glass getting closer to the user:
1.  **Base Layer:** `surface` (#0b1326) - The foundation.
2.  **Recessed Areas:** `surface-container-lowest` (#060e20) - Used for input wells or "sunken" timeline tracks.
3.  **Standard Containers:** `surface-container` (#171f33) - The primary card level.
4.  **Raised Elements:** `surface-container-highest` (#2d3449) - Modals and floating popovers.

### Glassmorphism & The Signature "Soul"
To prevent the UI from feeling flat, apply **Glassmorphism** to floating elements (Sidebars, Top Navigation):
*   **Fill:** `surface-container` at 70% opacity.
*   **Backdrop Blur:** 20px to 40px.
*   **Gradients:** Use a subtle linear gradient on primary actions transitioning from `primary` (#ddb7ff) to `primary-container` (#b76dff) at a 45-degree angle to provide a tactile, "lit from within" quality.

---

## 3. Typography: Editorial Authority
We utilize a dual-font strategy to balance character with high-utility legibility.

*   **Display & Headlines (Manrope):** Chosen for its geometric precision and modern "tech-premium" feel. Use `display-lg` and `headline-md` for high-impact AI generation prompts and hero stats.
*   **Interface & Body (Inter):** The workhorse. Inter’s tall x-height ensures that even at `body-sm` (0.75rem), video metadata remains hyper-legible.
*   **Hierarchy Note:** Use `label-md` in uppercase with 0.05em letter-spacing for category headers to create a "technical blueprint" aesthetic.

---

## 4. Elevation & Depth: Tonal Layering
Traditional shadows are often too "muddy" for dark mode. We use **Tonal Layering** and **Ambient Glows**.

*   **The Layering Principle:** Place a `surface-container-low` card atop a `surface-container-lowest` background to create a soft, natural lift.
*   **Ambient Shadows:** For floating modals, use a shadow with a 40px blur, 0% spread, and an opacity of 12%. Use the `surface_tint` (#ddb7ff) as the shadow color to simulate light refracting through the UI.
*   **The "Ghost Border" Fallback:** If high-contrast accessibility is required, use `outline-variant` at 15% opacity. Never use 100% opaque lines.
*   **Interactive Glow:** Primary buttons should emit a `secondary` (#5de6ff) outer glow (blur: 15px) only during the `hover` state to signify "active energy."

---

## 5. Components

### Buttons & Chips
*   **Primary Button:** Uses the `xl` (3rem) radius. Background: `primary` gradient. Text: `on-primary-fixed`.
*   **Secondary/Ghost:** No fill. `Ghost Border` (15% `outline-variant`). On hover, fill with 10% `secondary` opacity.
*   **Action Chips:** Use `md` (1.5rem) radius. Use `surface-container-high` for inactive states and `secondary` for active "filtering" states.

### Cards & Lists
*   **Video Cards:** No borders. Use `surface-container` with an `xl` corner radius. Separation is achieved through the Spacing Scale `4` (1.4rem) margin.
*   **The Content List:** Forbid divider lines. Use alternating `surface` and `surface-container-low` backgrounds or simply consistent vertical whitespace.

### Input Fields
*   **Text Inputs:** `surface-container-lowest` fill. Large `DEFAULT` (1rem) radius. On focus, the border transitions from "Ghost" to a 1px `secondary` glow.

### Specialized AI Components
*   **The Generation Timeline:** A horizontal track using `surface-container-lowest` with a "Glass" playhead using `secondary_fixed`.
*   **Prompt Injector:** A large, `xl` rounded text area using `surface-container-highest` with a subtle 5% `primary` tint to indicate its importance.

---

## 6. Do's and Don'ts

### Do
*   **Do** use asymmetrical layouts (e.g., a wide video preview paired with a slim, high-density metadata column).
*   **Do** leverage the `xl` (3rem) corner radius for large containers to soften the "tech" feel.
*   **Do** use "Motion as Layering"—when a drawer opens, use a backdrop blur to maintain the sense of place.

### Don't
*   **Don't** use pure black (#000000). Always use the `background` token (#0b1326) to maintain depth.
*   **Don't** use 1px dividers. They shatter the "Cinematic Void" illusion and feel like a template.
*   **Don't** use high-saturation reds for errors. Use the `error` (#ffb4ab) token, which is tuned for dark-mode harmony.

### Accessibility Note
While we prioritize aesthetics, ensure `on-surface` text maintains at least a 4.5:1 contrast ratio against `surface-container` tiers. Use the `secondary` (#5de6ff) accent for critical interactive paths to ensure visibility.