---
name: Ethereal Logic
colors:
  surface: '#0f1419'
  surface-dim: '#0f1419'
  surface-bright: '#353a3f'
  surface-container-lowest: '#0a0f13'
  surface-container-low: '#171c21'
  surface-container: '#1b2025'
  surface-container-high: '#252a30'
  surface-container-highest: '#30353b'
  on-surface: '#dee3ea'
  on-surface-variant: '#c1c7c9'
  inverse-surface: '#dee3ea'
  inverse-on-surface: '#2c3136'
  outline: '#8b9294'
  outline-variant: '#42484a'
  surface-tint: '#afcbd3'
  primary: '#afcbd3'
  on-primary: '#19343a'
  primary-container: '#0d2a30'
  on-primary-container: '#769299'
  inverse-primary: '#486369'
  secondary: '#abcbe0'
  on-secondary: '#133445'
  secondary-container: '#2b4a5c'
  on-secondary-container: '#9ab9ce'
  tertiary: '#b8cac9'
  on-tertiary: '#233333'
  tertiary-container: '#192929'
  on-tertiary-container: '#809190'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#cae8ef'
  primary-fixed-dim: '#afcbd3'
  on-primary-fixed: '#011f25'
  on-primary-fixed-variant: '#304b51'
  secondary-fixed: '#c7e7fd'
  secondary-fixed-dim: '#abcbe0'
  on-secondary-fixed: '#001e2c'
  on-secondary-fixed-variant: '#2b4a5c'
  tertiary-fixed: '#d4e6e5'
  tertiary-fixed-dim: '#b8cac9'
  on-tertiary-fixed: '#0e1e1e'
  on-tertiary-fixed-variant: '#3a4a49'
  background: '#0f1419'
  on-background: '#dee3ea'
  surface-variant: '#30353b'
typography:
  display-lg:
    fontFamily: Playfair Display
    fontSize: 48px
    fontWeight: '700'
    lineHeight: '1.1'
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Playfair Display
    fontSize: 32px
    fontWeight: '600'
    lineHeight: '1.2'
  headline-lg-mobile:
    fontFamily: Playfair Display
    fontSize: 28px
    fontWeight: '600'
    lineHeight: '1.2'
  body-lg:
    fontFamily: Hanken Grotesk
    fontSize: 18px
    fontWeight: '400'
    lineHeight: '1.6'
  body-md:
    fontFamily: Hanken Grotesk
    fontSize: 16px
    fontWeight: '400'
    lineHeight: '1.5'
  label-sm:
    fontFamily: JetBrains Mono
    fontSize: 13px
    fontWeight: '500'
    lineHeight: '1.2'
    letterSpacing: 0.05em
  code-block:
    fontFamily: JetBrains Mono
    fontSize: 14px
    fontWeight: '400'
    lineHeight: '1.7'
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  unit: 4px
  gutter: 24px
  margin-mobile: 16px
  margin-desktop: 40px
  container-max: 1440px
---

## Brand & Style

The design system is built for a "Dynamic Agent Room," focusing on a calm, sophisticated, and intellectually stimulating environment. It targets power users, developers, and AI researchers who require deep focus. The emotional response is one of "Technical Serenity"—a workspace that feels both high-performance and quiet.

The design style is a hybrid of **Minimalism** and **Soft Glassmorphism**. It eschews the common "startup purple" in favor of deep oceanic tones and atmospheric depth. Instead of flat grays, the interface uses "textured light"—subtle gradients and backdrops that feel like looking through calibrated lenses. Elements are layered using translucent surfaces and soft blurs to maintain a sense of airiness despite a darker color palette.

## Colors

The palette is rooted in **Deep Teal (#0D2A30)** and **Slate Blue (#7897AB)**, creating a professional and focused atmosphere. 

- **Primary**: Deep Teal, used for the main background and structural grounding.
- **Secondary**: Slate Blue, used for inactive states, borders, and secondary text.
- **Accent**: Ethereal Light (#E0F2F1), a crisp, mint-tinted white used for high-contrast highlights and primary buttons.
- **Neutral**: Muted Charcoal (#1A1F24), used for surface layering and container backgrounds.

Avoid any warm creams or terracotta. Grays must always be cool-toned, leaning toward blue or teal to maintain the "textured light" feel. Status indicators should use low-vibrancy greens and blues to avoid breaking the calm aesthetic.

## Typography

This design system utilizes an expressive serif for headings to convey sophistication, contrasted with a sharp, contemporary sans-serif for functional UI.

- **Headlines**: **Playfair Display** provides an editorial, refined feel. It should be used with tight tracking in large sizes.
- **Body**: **Hanken Grotesk** offers a clean, modern geometric structure that ensures readability during long sessions.
- **Labels & Code**: **JetBrains Mono** is used for technical metadata, developer panels, and status indicators to reinforce the "Agent Room" utility.

Typography should favor generous line heights to maintain the "Calm" atmosphere. All caps should be reserved strictly for small labels using the mono font.

## Layout & Spacing

The layout follows a **Fluid Grid** model with high internal margins to prevent visual clutter. 

- **Grid**: A 12-column system for desktop, 4-column for mobile.
- **Rhythm**: Uses a 4px base unit. Component padding should lean towards "spacious" (e.g., 16px or 24px) rather than "compact."
- **Safe Areas**: Substantial "breathing room" (40px+) at the edges of the screen to isolate the workspace.
- **Responsiveness**: On mobile, the editorial serif headings scale down significantly, and developer panels collapse into bottom sheets or full-screen overlays to preserve the focus on the central agent interaction.

## Elevation & Depth

Hierarchy is established through **Glassmorphism** and **Tonal Layers** rather than heavy shadows.

- **Surfaces**: Use semi-transparent backgrounds (e.g., `rgba(26, 31, 36, 0.7)`) with a `20px` backdrop-blur.
- **Borders**: Instead of hard shadows, use "Ghost Borders"—1px solid strokes with very low opacity (10-15%) tinted with the primary teal.
- **Glows**: High-priority elements (like active status indicators) use a very soft, diffused outer glow of the same color to simulate "textured light" emitting from the screen.
- **Depth**: Background elements are slightly darker and more blurred, while active foreground elements are crisper and more opaque.

## Shapes

The shape language is **Rounded**, balancing technical precision with organic comfort. 

- **Base Radius**: 0.5rem (8px) for standard inputs and small cards.
- **Large Radius**: 1.5rem (24px) for the main chat bubbles/message turns and large containers.
- **Pill**: Used exclusively for status badges and primary action buttons to make them instantly recognizable as interactive.

## Components

- **Message Turns**: AI responses feature a subtle gradient background (Deep Teal to slightly lighter Slate Blue) with a soft blur. User messages are outlined "Ghost" styles to maintain a clear visual dialogue.
- **Buttons**: Primary buttons are the "Ethereal Light" color with dark text. Secondary buttons are transparent with a thin Slate Blue border.
- **Input Fields**: Minimalist design. No background fill when inactive; only a bottom border that expands into a full "Ghost" frame on focus.
- **Developer Panels**: Housed in semi-opaque containers on the right/left. Use mono-type for all content. Scrollbars should be thin and color-matched to the background.
- **Status Indicators**: Small, pulsing "textured light" dots. Blue for processing, Teal for ready, and a soft muted Red for errors.
- **Motion**: Every interaction must feel "weighted" but smooth. Use `cubic-bezier(0.22, 1, 0.36, 1)` for transitions. Elements should slide 4px up while fading in to create a "reveal" effect.