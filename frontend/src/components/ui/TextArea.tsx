import {useId, type TextareaHTMLAttributes} from 'react';

type TextAreaProps = TextareaHTMLAttributes<HTMLTextAreaElement> & {
  label: string;
};

/** 何行か書ける入力欄。見た目は TextInput と同じ。 */
export function TextArea({label, id, ...rest}: TextAreaProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  return (
    <div className="field">
      <label htmlFor={inputId} className="field__label field__label--strong">
        {label}
      </label>
      <textarea id={inputId} className="field__input field__input--area" rows={3} {...rest} />
    </div>
  );
}
