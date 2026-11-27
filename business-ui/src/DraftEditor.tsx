import { useState, type FormEvent } from 'react';
import { money, type Draft, type DraftLine, type Order, type Project } from './api';

export type DraftTarget =
  { kind: 'new'; orderId: string; key: string } | { kind: 'existing'; draft: Draft };
type EditLine = { key: string; requirement_id: string; product_id: string; quantity: string };
type Props = {
  target: DraftTarget;
  disabled: boolean;
  pending: boolean;
  order?: Order;
  project?: Project;
  onSave: (body: Record<string, unknown>) => void;
  onFeedback: (kind: 'success' | 'error', title: string, message: string) => void;
};

const line = (value?: DraftLine): EditLine => ({
  key: crypto.randomUUID(),
  requirement_id: value?.requirement_id ?? '',
  product_id: value?.product_id ?? '',
  quantity: String(value?.quantity ?? 1),
});
const normalizedLines = (values: DraftLine[]) =>
  JSON.stringify(
    values
      .map(({ requirement_id, product_id, quantity }) => ({ requirement_id, product_id, quantity }))
      .sort(
        (a, b) =>
          a.requirement_id.localeCompare(b.requirement_id) ||
          a.product_id.localeCompare(b.product_id),
      ),
  );

export default function DraftEditor({
  target,
  disabled,
  pending,
  order,
  project,
  onSave,
  onFeedback,
}: Props) {
  const draft = target.kind === 'existing' ? target.draft : undefined;
  const orderId = draft?.order_id ?? (target.kind === 'new' ? target.orderId : '');
  const [location, setLocation] = useState(draft?.delivery_location_id ?? '');
  const [lines, setLines] = useState<EditLine[]>(() => (draft ? draft.lines.map(line) : [line()]));
  const matchingOrder = order?.order_id === orderId ? order : undefined;
  const matchingProject =
    project?.project_id === (draft?.project_id ?? matchingOrder?.project_id) ? project : undefined;

  function updateLine(key: string, field: keyof Omit<EditLine, 'key'>, value: string) {
    setLines((previous) =>
      previous.map((item) => (item.key === key ? { ...item, [field]: value } : item)),
    );
  }

  function save(event: FormEvent) {
    event.preventDefault();
    if (
      !lines.every(
        (item) =>
          /^\d+$/.test(item.quantity) &&
          Number(item.quantity) >= 1 &&
          Number(item.quantity) <= 1000,
      )
    ) {
      onFeedback(
        'error',
        'Check line quantities',
        'Use whole numbers from 1 to 1,000 for each line.',
      );
      return;
    }
    if (
      !location.trim() ||
      lines.some((item) => !item.requirement_id.trim() || !item.product_id.trim())
    ) {
      onFeedback(
        'error',
        'Check draft references',
        'Supply a destination, requirement ID and product ID.',
      );
      return;
    }
    const proposedLines = lines.map((item) => ({
      requirement_id: item.requirement_id.trim(),
      product_id: item.product_id.trim(),
      quantity: Number(item.quantity),
    }));
    const body: Record<string, unknown> = {};
    if (draft) {
      body.expected_version = draft.version;
      if (normalizedLines(proposedLines) !== normalizedLines(draft.lines))
        body.lines = proposedLines;
      if (location.trim() !== draft.delivery_location_id)
        body.delivery_location_id = location.trim();
      if (Object.keys(body).length === 1) {
        onFeedback(
          'success',
          'No changes to save',
          'The lines and destination match the last saved draft. No request was sent.',
        );
        return;
      }
    } else {
      body.lines = proposedLines;
      body.delivery_location_id = location.trim();
    }
    onSave(body);
  }

  return (
    <>
      {draft && (
        <div className="saved-total">
          <div>
            <span className="card-eyebrow">LAST SAVED SERVER TOTAL</span>
            <strong>{money(draft.total_minor)}</strong>
          </div>
          <span className="small muted">
            Prices and totals are calculated by the API.
            <br />
            Unsaved edits are not included.
          </span>
        </div>
      )}
      <form onSubmit={save}>
        <fieldset disabled={disabled || draft?.status === 'locked'}>
          <div className="form-grid">
            <label>
              {draft ? 'Draft ID' : 'Order ID'}
              <input value={draft?.draft_id ?? orderId} readOnly required />
            </label>
            <label>
              Delivery location ID
              <input
                list="delivery-locations"
                value={location}
                onChange={(event) => setLocation(event.target.value)}
                required
              />
              <datalist id="delivery-locations">
                {matchingProject?.delivery_locations.map((item) => (
                  <option key={item.location_id} value={item.location_id}>
                    {item.address}
                  </option>
                ))}
              </datalist>
            </label>
          </div>
          {draft && (
            <p className="small muted editor-meta">
              Order {orderId} · {draft.draft_id} · Expected version {draft.version}. A conflict
              requires you to reload; updates are never retried automatically.
            </p>
          )}
          <div className="editor-heading">
            <h3>Draft lines</h3>
            {!draft && orderId === 'O-A' && (
              <button
                type="button"
                className="text-button"
                onClick={() => {
                  setLocation('LOC-A');
                  setLines([
                    line({ requirement_id: 'R-1', product_id: 'P-A', quantity: 8 }),
                    line({ requirement_id: 'R-1', product_id: 'P-B', quantity: 12 }),
                    line({ requirement_id: 'R-2', product_id: 'P-FIX', quantity: 10 }),
                  ]);
                }}
              >
                Use development example
              </button>
            )}
          </div>
          <p className="small muted">
            Each line identifies an order requirement, a product and whole units. Saving replaces
            the complete line collection.
          </p>
          <div className="line-list">
            {lines.map((item, index) => (
              <div className="editor-line" key={item.key}>
                <span className="line-number" aria-hidden="true">
                  {String(index + 1).padStart(2, '0')}
                </span>
                <label>
                  Requirement ID
                  <input
                    list="requirement-ids"
                    value={item.requirement_id}
                    onChange={(event) => updateLine(item.key, 'requirement_id', event.target.value)}
                    required
                    placeholder="R-1"
                  />
                </label>
                <label>
                  Product ID
                  <input
                    value={item.product_id}
                    onChange={(event) => updateLine(item.key, 'product_id', event.target.value)}
                    required
                    placeholder="P-A"
                  />
                </label>
                <label>
                  Units
                  <input
                    type="number"
                    min="1"
                    max="1000"
                    step="1"
                    value={item.quantity}
                    onChange={(event) => updateLine(item.key, 'quantity', event.target.value)}
                    required
                  />
                </label>
                <button
                  type="button"
                  className="remove-button"
                  aria-label={`Remove line ${index + 1}`}
                  disabled={lines.length === 1}
                  onClick={() =>
                    setLines((previous) => previous.filter((value) => value.key !== item.key))
                  }
                >
                  ×
                </button>
              </div>
            ))}
          </div>
          <datalist id="requirement-ids">
            {matchingOrder?.requirements.map((item) => (
              <option key={item.requirement_id} value={item.requirement_id} />
            ))}
          </datalist>
          <button
            type="button"
            className="text-button add-line"
            disabled={lines.length >= 100}
            onClick={() => setLines((previous) => [...previous, line()])}
          >
            + Add line
          </button>
          <div className="editor-actions">
            <p className="small muted">
              {draft
                ? 'Only supplied editable fields are sent to the API.'
                : 'Inventory and account access are checked when you save.'}
            </p>
            <button className="button" type="submit">
              {pending ? 'Saving…' : draft ? 'Save changes' : 'Create draft'}{' '}
              <span aria-hidden="true">→</span>
            </button>
          </div>
        </fieldset>
      </form>
      {draft?.status === 'locked' && (
        <p className="locked-notice">
          This draft is locked and cannot be edited. You can inspect it or start a new proposal if
          permitted.
        </p>
      )}
      {draft && (
        <details className="server-details">
          <summary>View last saved server lines</summary>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Requirement / product</th>
                  <th className="number">Units</th>
                  <th className="number">Unit price</th>
                  <th className="number">Line total</th>
                </tr>
              </thead>
              <tbody>
                {draft.lines.map((item) => (
                  <tr key={JSON.stringify([item.requirement_id, item.product_id])}>
                    <td>
                      {item.requirement_id} / {item.product_id}
                    </td>
                    <td className="number">{item.quantity}</td>
                    <td className="number">{money(item.unit_price_minor)}</td>
                    <td className="number">{money(item.line_total_minor)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      )}
    </>
  );
}
