import React from "react";

interface LanguageSelectorProps {
  value: string;
  onChange: (val: string) => void;
  label: string;
  id: string;
  disabled?: boolean;
  languages: string[];
  showAuto?: boolean;
  autoLabel?: string;
}

export const LanguageSelector: React.FC<LanguageSelectorProps> = ({
  value,
  onChange,
  label,
  id,
  disabled = false,
  languages,
  showAuto = false,
  autoLabel = "Autodetectar",
}) => {
  return (
    <div className="form-group">
      <label className="form-label" htmlFor={id}>
        {label}
      </label>
      <select
        id={id}
        className="form-select"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        disabled={disabled}
      >
        {showAuto && (
          <option value="auto">
            ✨ {autoLabel}
          </option>
        )}
        {languages.map((lang) => (
          <option key={lang} value={lang}>
            {lang}
          </option>
        ))}
      </select>
    </div>
  );
};
