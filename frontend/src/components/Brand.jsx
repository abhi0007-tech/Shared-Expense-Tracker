import { Users } from 'lucide-react';
export default function Brand() {
  return (
    <div className="brand">
      <span className="brand-mark">
        <Users size={22} />
      </span>
      <span>
        Shared<span className="brand-accent"> Space</span>
      </span>
    </div>
  );
}
