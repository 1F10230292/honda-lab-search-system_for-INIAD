import type {ButtonHTMLAttributes} from 'react';

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  /** primary は、強調するボタン（送信など）だけに使う。ほかは白地に枠線。 */
  variant?: 'primary' | 'plain';
};

export function Button({variant = 'plain', className = '', type = 'button', ...rest}: ButtonProps) {
  const variantClass = variant === 'primary' ? ' button--primary' : '';
  return <button type={type} className={`button${variantClass} ${className}`.trim()} {...rest} />;
}
