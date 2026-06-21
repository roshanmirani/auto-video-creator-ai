"use client";

import { forwardRef } from "react";

interface FormFieldProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label: string;
}

export const FormField = forwardRef<HTMLInputElement, FormFieldProps>(
  ({ label, id, ...props }, ref) => {
    return (
      <div>
        <label htmlFor={id} className="label-text">
          {label}
        </label>
        <input ref={ref} id={id} className="input-field" {...props} />
      </div>
    );
  }
);

FormField.displayName = "FormField";
