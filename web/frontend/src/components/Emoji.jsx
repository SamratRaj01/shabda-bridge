// Emoji drawn with Twemoji (the @twemoji/svg package), so flags look the same on every computer:
// Windows has no flag emoji of its own. The SVGs are bundled by Vite, so this works offline.
import nepal from "@twemoji/svg/1f1f3-1f1f5.svg";
import usa from "@twemoji/svg/1f1fa-1f1f8.svg";

const TWEMOJI = { "🇳🇵": nepal, "🇺🇸": usa };

export default function Emoji({ char, size = 20 }) {
  return <img className="emoji" src={TWEMOJI[char]} alt={char} width={size} height={size} draggable={false} />;
}
