import type {ButtonHTMLAttributes} from 'react';

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  /**
   * primary は、強調するボタン（送信など）だけに使う。plain は白地に枠線。
   * text は、枠のない文字だけのボタン（一覧の中やヘッダーの、小さな操作）。
   */
  variant?: 'primary' | 'plain' | 'text';
};

export function Button({variant = 'plain', className = '', type = 'button', ...rest}: ButtonProps) {
  const variantClass = variant === 'plain' ? '' : ` button--${variant}`;
  return <button type={type} className={`button${variantClass} ${className}`.trim()} {...rest} />;
}
