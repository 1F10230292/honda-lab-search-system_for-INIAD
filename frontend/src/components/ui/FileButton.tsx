import {useRef, type ChangeEvent} from 'react';
import {Button} from './Button';

type FileButtonProps = {
  label: string;
  /** 選べるファイルの種類（input の accept と同じ書き方）。 */
  accept: string;
  multiple?: boolean;
  disabled?: boolean;
  variant?: 'primary' | 'plain';
  onFiles: (files: File[]) => void;
};

/** ファイルを選ぶボタン。見た目は、ほかのボタンと同じ。 */
export function FileButton({
  label,
  accept,
  multiple = false,
  disabled = false,
  variant = 'plain',
  onFiles,
}: FileButtonProps) {
  const input = useRef<HTMLInputElement>(null);
  const choose = (event: ChangeEvent<HTMLInputElement>) => {
    const files = [...(event.target.files ?? [])];
    // 同じファイルを、続けてもう一度選べるようにする
    event.target.value = '';
    if (files.length > 0) onFiles(files);
  };
  return (
    <>
      <input
        ref={input}
        type="file"
        accept={accept}
        multiple={multiple}
        className="visually-hidden"
        tabIndex={-1}
        aria-hidden="true"
        onChange={choose}
      />
      <Button variant={variant} disabled={disabled} onClick={() => input.current?.click()}>
        {label}
      </Button>
    </>
  );
}
