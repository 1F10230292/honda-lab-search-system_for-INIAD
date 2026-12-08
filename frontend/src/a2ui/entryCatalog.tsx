import {createComponentImplementation} from '@a2ui/react';
import {Catalog} from '@a2ui/web_core';
import {CommonSchemas} from '@a2ui/web_core/v1_0';
import type {FormEvent} from 'react';
import {z} from 'zod';
import {Button} from '../components/ui/Button';
import {TextArea} from '../components/ui/TextArea';

// backend/app/schemas/a2ui.py の ENTRY_CATALOG_ID と同じにする
export const ENTRY_CATALOG_ID = 'https://thesis-search.local/catalogs/entry/v1';

const SearchFormApi = {
  name: 'SearchForm',
  schema: z.object({
    label: CommonSchemas.DynamicString,
    placeholder: CommonSchemas.DynamicString,
    value: CommonSchemas.DynamicString,
    submitLabel: CommonSchemas.DynamicString,
    usedLabel: CommonSchemas.DynamicString,
    disabled: CommonSchemas.DynamicBoolean,
    onSubmit: CommonSchemas.Action,
  }),
};

const SearchForm = createComponentImplementation(SearchFormApi, ({props}) => {
  const value = props.value ?? '';
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (value.trim() !== '' && !props.disabled) props.onSubmit();
  };
  return (
    <form className="entry-form" onSubmit={submit}>
      <TextArea
        label={props.label ?? ''}
        placeholder={props.placeholder ?? ''}
        value={value}
        disabled={props.disabled ?? false}
        maxLength={500}
        onChange={event => props.setValue(event.target.value)}
      />
      <Button type="submit" variant="primary" disabled={props.disabled || value.trim() === ''}>
        {props.disabled ? props.usedLabel : props.submitLabel}
      </Button>
    </form>
  );
});

const FieldButtonsApi = {
  name: 'FieldButtons',
  schema: z.object({
    options: z.array(
      z.object({label: z.string(), count: z.number(), onSelect: CommonSchemas.Action}),
    ),
    disabled: CommonSchemas.DynamicBoolean,
    selected: CommonSchemas.DynamicString,
  }),
};

const FieldButtons = createComponentImplementation(FieldButtonsApi, ({props}) => (
  <div className="entry-fields" role="group" aria-label="分野">
    {props.options.map(option => (
      <Button
        key={option.label}
        disabled={props.disabled ?? false}
        aria-pressed={props.selected === option.label}
        className="entry-fields__option"
        onClick={() => option.onSelect()}
      >
        <span>{option.label}</span>
        <span className="entry-fields__count">{option.count}件</span>
      </Button>
    ))}
  </div>
));

/** 入口で出してよい部品は、この 2 つだけ。ここに無い部品が届いても、表示されない。 */
export const entryCatalog = new Catalog(ENTRY_CATALOG_ID, '1.0', [SearchForm, FieldButtons], []);
