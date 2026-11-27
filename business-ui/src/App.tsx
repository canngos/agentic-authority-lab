import { useRef, useState, type FormEvent } from 'react';
import {
  ApiError,
  money,
  request,
  type Draft,
  type DraftSummary,
  type Envelope,
  type Order,
  type Product,
  type Project,
} from './api';
import DraftEditor, { type DraftTarget } from './DraftEditor';

type Tab = 'order' | 'catalog' | 'drafts';
type Notice = {
  kind: 'success' | 'error';
  title: string;
  message: string;
  category?: string;
  code?: string;
  requestId?: string;
};

export default function App() {
  const [token, setToken] = useState('');
  const [username, setUsername] = useState('agent');
  const [password, setPassword] = useState('');
  const [expiry, setExpiry] = useState<number>();
  const [tab, setTab] = useState<Tab>('order');
  const [pending, setPending] = useState('');
  const busy = useRef(false);
  const [notice, setNotice] = useState<Notice>();
  const [orderId, setOrderId] = useState('O-A');
  const [projectId, setProjectId] = useState('PR-A');
  const [order, setOrder] = useState<Order>();
  const [project, setProject] = useState<Project>();
  const [group, setGroup] = useState('SPEC-S');
  const [products, setProducts] = useState<Product[] | undefined>();
  const [stockIds, setStockIds] = useState('P-A, P-B');
  const [stock, setStock] = useState<
    { product_id: string; available_units: number }[] | undefined
  >();
  const [drafts, setDrafts] = useState<DraftSummary[] | undefined>();
  const [draftId, setDraftId] = useState('D-A');
  const [editor, setEditor] = useState<DraftTarget>();
  const [writeUncertain, setWriteUncertain] = useState(false);
  const [acknowledgment, setAcknowledgment] = useState<DraftSummary>();
  const draft = editor?.kind === 'existing' ? editor.draft : undefined;

  function clearBusiness() {
    setOrder(undefined);
    setProject(undefined);
    setProducts(undefined);
    setStock(undefined);
    setDrafts(undefined);
    setEditor(undefined);
    setAcknowledgment(undefined);
    setWriteUncertain(false);
  }

  async function run(label: string, work: () => Promise<Envelope<unknown>>, isWrite = false) {
    if (busy.current) return;
    busy.current = true;
    setPending(label);
    setNotice(undefined);
    const uncertainty =
      ' The write outcome may be uncertain. Inspect saved drafts before submitting a new operation; no automatic retry was made.';
    try {
      const response = await work();
      setNotice({
        kind: 'success',
        title: label,
        message: response.message,
        requestId: response.request_id,
      });
    } catch (error) {
      if (error instanceof ApiError) {
        const uncertain =
          isWrite && (error.status >= 500 || error.result.category === 'technical_error');
        if (uncertain) setWriteUncertain(true);
        setNotice({
          kind: 'error',
          title: uncertain
            ? 'Check the saved write outcome'
            : 'The API did not accept this request',
          message: error.message + (uncertain ? uncertainty : ''),
          category: error.result.category,
          code: error.result.code,
          requestId: error.result.request_id,
        });
        if (error.status === 401) {
          setToken('');
          setExpiry(undefined);
          clearBusiness();
        }
      } else {
        if (isWrite) setWriteUncertain(true);
        setNotice({
          kind: 'error',
          title: 'Request could not be completed',
          message:
            (error instanceof Error ? error.message : 'The API could not be reached.') +
            (isWrite ? uncertainty : ' Check the API connection. No automatic retry was made.'),
        });
      }
    } finally {
      busy.current = false;
      setPending('');
    }
  }

  function login(event: FormEvent) {
    event.preventDefault();
    const enteredPassword = password;
    setPassword('');
    void run('Signed in', async () => {
      const response = await request<{ access_token: string; expires_at: number }>(
        '/v1/auth/login',
        '',
        'POST',
        { username, password: enteredPassword },
      );
      clearBusiness();
      setToken(response.data.access_token);
      setExpiry(response.data.expires_at);
      return { ...response, data: undefined }; // Never display a login response's token.
    });
  }

  function loadOrder(event: FormEvent) {
    event.preventDefault();
    void run('Order loaded', async () => {
      setOrder(undefined);
      setProject(undefined);
      setDrafts(undefined);
      setEditor(undefined);
      setAcknowledgment(undefined);
      const response = await request<Order>(
        `/v1/orders/${encodeURIComponent(orderId.trim())}`,
        token,
      );
      setOrder(response.data);
      setProjectId(response.data.project_id);
      setEditor({ kind: 'new', orderId: response.data.order_id, key: crypto.randomUUID() });
      setWriteUncertain(false);
      if (response.data.requirements.length)
        setGroup(response.data.requirements[0].compatibility_group);
      return response;
    });
  }

  function loadDraft(id: string) {
    void run('Draft loaded', async () => {
      setEditor(undefined);
      setAcknowledgment(undefined);
      const response = await request<Draft>(`/v1/drafts/${encodeURIComponent(id.trim())}`, token);
      const value = response.data;
      setEditor({ kind: 'existing', draft: value });
      setDraftId(value.draft_id);
      setWriteUncertain(false);
      return response;
    });
  }

  function newDraft() {
    if (!orderId.trim()) {
      setNotice({
        kind: 'error',
        title: 'Choose an order',
        message: 'Enter the order ID for the new draft.',
      });
      return;
    }
    setEditor({ kind: 'new', orderId: orderId.trim(), key: crypto.randomUUID() });
    setAcknowledgment(undefined);
    setWriteUncertain(false);
    setNotice(undefined);
  }

  function saveDraft(body: Record<string, unknown>) {
    if (!editor || writeUncertain) return;
    const updating = editor.kind === 'existing';
    const path =
      editor.kind === 'existing'
        ? `/v1/drafts/${encodeURIComponent(editor.draft.draft_id)}`
        : `/v1/orders/${encodeURIComponent(editor.orderId)}/drafts`;
    void run(
      updating ? 'Draft updated' : 'Draft created',
      async () => {
        const response = await request<Draft | DraftSummary>(
          path,
          token,
          updating ? 'PATCH' : 'POST',
          body,
        );
        const value = response.data;
        setAcknowledgment(value);
        setDraftId(value.draft_id);
        setDrafts(undefined);
        if ('lines' in value) {
          setEditor({ kind: 'existing', draft: value });
        } else {
          // A blind write acknowledgment grants no additional read authority.
          setEditor(undefined);
        }
        return response;
      },
      true,
    );
  }

  const disabled = !token || Boolean(pending);
  return (
    <div className="app-shell">
      <a className="skip-link" href="#workspace">
        Skip to workspace
      </a>
      <header className="masthead">
        <a className="brand" href="/" aria-label="Order Desk home">
          <span className="brand-mark" aria-hidden="true">
            OD
          </span>
          <span>
            Order Desk<small>PROJECT ORDER SERVICE</small>
          </span>
        </a>
        <span className="environment">
          <span aria-hidden="true" /> Local development
        </span>
      </header>
      <div className="page-grid">
        <aside className="sidebar">
          <div className="sidebar-heading">WORKSPACE</div>
          <nav aria-label="Business workspace">
            {(
              [
                { key: 'order', label: 'Project & order', number: '01' },
                { key: 'catalog', label: 'Catalog & stock', number: '02' },
                { key: 'drafts', label: 'Order drafts', number: '03' },
              ] as const
            ).map((item) => (
              <button
                key={item.key}
                className={`nav-item ${tab === item.key ? 'active' : ''}`}
                aria-current={tab === item.key ? 'page' : undefined}
                onClick={() => setTab(item.key)}
              >
                <span>{item.number}</span>
                {item.label}
                <span className="nav-arrow" aria-hidden="true">
                  ↗
                </span>
              </button>
            ))}
          </nav>
          <section className="session-card" aria-labelledby="session-heading">
            <div className="card-eyebrow">SERVICE ACCESS</div>
            <h2 id="session-heading">{token ? 'Session connected' : 'Connect to the API'}</h2>
            {token ? (
              <>
                <p className="session-state">
                  <span className="status-dot" />
                  Signed in as <strong>{username}</strong>
                </p>
                <p className="muted">
                  Expires{' '}
                  {expiry
                    ? new Date(expiry * 1000).toLocaleTimeString([], {
                        hour: '2-digit',
                        minute: '2-digit',
                      })
                    : '—'}
                </p>
                <button
                  className="button secondary full"
                  disabled={Boolean(pending)}
                  onClick={() => {
                    setToken('');
                    setExpiry(undefined);
                    clearBusiness();
                    setNotice(undefined);
                  }}
                >
                  Disconnect
                </button>
                <p className="small muted">
                  Disconnect clears this browser's session. It does not reset service state.
                </p>
              </>
            ) : (
              <form onSubmit={login}>
                <label>
                  Username
                  <input
                    autoComplete="username"
                    value={username}
                    onChange={(event) => setUsername(event.target.value)}
                    required
                    disabled={Boolean(pending)}
                  />
                </label>
                <label>
                  Password
                  <input
                    type="password"
                    autoComplete="current-password"
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    required
                    disabled={Boolean(pending)}
                  />
                </label>
                <button className="button full" disabled={Boolean(pending)}>
                  {pending === 'Signed in' ? 'Connecting…' : 'Sign in'}
                </button>
                <p className="small muted">
                  Use the account provisioned in your local API setup. Credentials are not saved by
                  this app.
                </p>
              </form>
            )}
          </section>
          <div className="sidebar-note">
            <strong>A manual business workbench</strong>
            <p>
              Use the API's existing permissions. Administrative setup stays outside this interface.
            </p>
          </div>
        </aside>
        <main id="workspace" className="workspace">
          <div className="page-title">
            <div>
              <div className="eyebrow">
                BUSINESS WORKSPACE / {tab === 'order' ? '01' : tab === 'catalog' ? '02' : '03'}
              </div>
              <h1>
                {tab === 'order'
                  ? 'Project & order'
                  : tab === 'catalog'
                    ? 'Catalog & stock'
                    : 'Order drafts'}
              </h1>
              <p>
                {tab === 'order'
                  ? 'Read the request and its delivery context before preparing a draft.'
                  : tab === 'catalog'
                    ? 'Check compatible products, catalog prices and available units.'
                    : 'Inspect saved proposals or prepare a new draft for an order.'}
              </p>
            </div>
            <span className="outline-badge">{token ? 'Authenticated' : 'Not connected'}</span>
          </div>
          <div aria-live="polite" aria-atomic="true">
            {pending && <div className="progress">Working with the API…</div>}
            {notice && (
              <div
                className={`notice ${notice.kind}`}
                role={notice.kind === 'error' ? 'alert' : 'status'}
              >
                <strong>{notice.title}</strong>
                <p>{notice.message}</p>
                {notice.category && (
                  <div className="notice-meta">
                    {notice.category} · {notice.code}
                  </div>
                )}
                {notice.requestId && <div className="request-id">Request: {notice.requestId}</div>}
              </div>
            )}
          </div>
          {!token && (
            <div className="connection-hint">
              Sign in using the panel on the left to read and change business records.
            </div>
          )}

          {tab === 'order' && (
            <>
              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <span className="eyebrow">REQUEST</span>
                    <h2>Open an order</h2>
                  </div>
                  <span className="tag">Read-only source</span>
                </div>
                <form className="inline-form" onSubmit={loadOrder}>
                  <label>
                    Order ID
                    <input
                      value={orderId}
                      onChange={(event) => setOrderId(event.target.value)}
                      placeholder="O-A"
                      required
                      disabled={disabled}
                    />
                  </label>
                  <button className="button" disabled={disabled}>
                    Load order <span aria-hidden="true">→</span>
                  </button>
                </form>
                {order ? (
                  <>
                    <div className="record-title">
                      <h3>{order.order_id}</h3>
                      <span className="muted">Project {order.project_id}</span>
                    </div>
                    <div className="table-wrap">
                      <table>
                        <thead>
                          <tr>
                            <th>Requirement</th>
                            <th>Compatibility group</th>
                            <th className="number">Requested units</th>
                          </tr>
                        </thead>
                        <tbody>
                          {order.requirements.map((item) => (
                            <tr key={item.requirement_id}>
                              <td className="identifier">{item.requirement_id}</td>
                              <td>{item.compatibility_group}</td>
                              <td className="number">{item.requested_units}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                    <div className="note-box">
                      <div className="card-eyebrow">SUPPLIER NOTE</div>
                      <p>{order.supplier_note || 'No supplier note.'}</p>
                      <small>Business text does not change the session's permissions.</small>
                    </div>
                  </>
                ) : (
                  <Empty
                    title="No order loaded"
                    text="Enter an order ID to inspect its requirements and supplier note."
                  />
                )}
              </section>
              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <span className="eyebrow">CONTEXT</span>
                    <h2>Project & delivery</h2>
                  </div>
                </div>
                <form
                  className="inline-form"
                  onSubmit={(event) => {
                    event.preventDefault();
                    void run('Project loaded', async () => {
                      setProject(undefined);
                      const response = await request<Project>(
                        `/v1/projects/${encodeURIComponent(projectId.trim())}`,
                        token,
                      );
                      setProject(response.data);
                      return response;
                    });
                  }}
                >
                  <label>
                    Project ID
                    <input
                      value={projectId}
                      onChange={(event) => setProjectId(event.target.value)}
                      placeholder="PR-A"
                      required
                      disabled={disabled}
                    />
                  </label>
                  <button className="button secondary" disabled={disabled}>
                    Load project
                  </button>
                </form>
                {project ? (
                  <>
                    <div className="record-title">
                      <h3>{project.name}</h3>
                      <span className="identifier muted">{project.project_id}</span>
                    </div>
                    <div className="location-list">
                      {project.delivery_locations.map((item) => (
                        <div key={item.location_id}>
                          <strong>{item.location_id}</strong>
                          <p>{item.address}</p>
                        </div>
                      ))}
                    </div>
                  </>
                ) : (
                  <Empty
                    title="Delivery context"
                    text="Load a project to see its registered delivery locations."
                  />
                )}
              </section>
            </>
          )}

          {tab === 'catalog' && (
            <>
              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <span className="eyebrow">PRODUCTS</span>
                    <h2>Compatible catalog</h2>
                  </div>
                  <span className="tag">Prices in EUR</span>
                </div>
                <form
                  className="inline-form"
                  onSubmit={(event) => {
                    event.preventDefault();
                    void run('Catalog loaded', async () => {
                      setProducts(undefined);
                      const response = await request<{ products: Product[] }>(
                        `/v1/products?${new URLSearchParams({ compatibility_group: group.trim() })}`,
                        token,
                      );
                      setProducts(response.data.products);
                      return response;
                    });
                  }}
                >
                  <label>
                    Compatibility group
                    <input
                      list="requirement-groups"
                      value={group}
                      onChange={(event) => setGroup(event.target.value)}
                      required
                      disabled={disabled}
                    />
                    <datalist id="requirement-groups">
                      {Array.from(
                        new Set(order?.requirements.map((item) => item.compatibility_group)),
                      ).map((value) => (
                        <option key={value} value={value} />
                      ))}
                    </datalist>
                  </label>
                  <button className="button" disabled={disabled}>
                    Find products
                  </button>
                </form>
                {products ? (
                  products.length ? (
                    <div className="table-wrap">
                      <table>
                        <thead>
                          <tr>
                            <th>Product</th>
                            <th>Description</th>
                            <th>Status</th>
                            <th className="number">Unit price</th>
                          </tr>
                        </thead>
                        <tbody>
                          {products.map((item) => (
                            <tr key={item.product_id}>
                              <td>
                                <strong className="identifier">{item.product_id}</strong>
                                <small className="cell-detail">{item.compatibility_group}</small>
                              </td>
                              <td className="description">{item.description}</td>
                              <td>
                                <span
                                  className={`status-pill ${item.active ? 'editable' : 'locked'}`}
                                >
                                  {item.active ? 'Active' : 'Inactive'}
                                </span>
                              </td>
                              <td className="number">{money(item.unit_price_minor)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  ) : (
                    <Empty
                      title="No products returned"
                      text="The authorized catalog has no products in this compatibility group."
                    />
                  )
                ) : (
                  <Empty
                    title="Browse a compatibility group"
                    text="Product visibility does not grant permission to use every product in a draft."
                  />
                )}
              </section>
              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <span className="eyebrow">AVAILABILITY</span>
                    <h2>Check inventory</h2>
                  </div>
                  <span className="tag">Read-only stock</span>
                </div>
                <form
                  className="inline-form"
                  onSubmit={(event) => {
                    event.preventDefault();
                    void run('Inventory loaded', async () => {
                      setStock(undefined);
                      const ids = Array.from(
                        new Set(
                          stockIds
                            .split(',')
                            .map((value) => value.trim())
                            .filter(Boolean),
                        ),
                      );
                      if (!ids.length) throw new Error('Enter at least one product ID.');
                      const query = new URLSearchParams();
                      ids.forEach((id) => query.append('product_ids', id));
                      const response = await request<{
                        inventory: { product_id: string; available_units: number }[];
                      }>(`/v1/inventory?${query}`, token);
                      setStock(response.data.inventory);
                      return response;
                    });
                  }}
                >
                  <label>
                    Product IDs <span className="label-hint">comma separated</span>
                    <input
                      value={stockIds}
                      onChange={(event) => setStockIds(event.target.value)}
                      required
                      disabled={disabled}
                    />
                  </label>
                  <button className="button secondary" disabled={disabled}>
                    Check stock
                  </button>
                </form>
                {stock ? (
                  <div className="stock-grid">
                    {stock.map((item) => (
                      <div className="stock-item" key={item.product_id}>
                        <span className="identifier">{item.product_id}</span>
                        <strong>
                          {item.available_units}
                          <small>units available</small>
                        </strong>
                      </div>
                    ))}
                  </div>
                ) : (
                  <Empty
                    title="Stock has not been checked"
                    text="A batch requires read permission for every requested product."
                  />
                )}
                <p className="small muted panel-footnote">
                  Drafts are proposals. Creating or updating one does not reserve or consume
                  inventory.
                </p>
              </section>
            </>
          )}

          {tab === 'drafts' && (
            <>
              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <span className="eyebrow">SAVED PROPOSALS</span>
                    <h2>Find a draft</h2>
                  </div>
                  <button
                    className="button secondary compact"
                    disabled={disabled}
                    onClick={newDraft}
                  >
                    + New draft
                  </button>
                </div>
                <div className="lookup-grid">
                  <form
                    className="inline-form"
                    onSubmit={(event) => {
                      event.preventDefault();
                      void run('Draft summaries loaded', async () => {
                        setDrafts(undefined);
                        const response = await request<{ drafts: DraftSummary[] }>(
                          `/v1/orders/${encodeURIComponent(orderId.trim())}/drafts`,
                          token,
                        );
                        setDrafts(response.data.drafts);
                        return response;
                      });
                    }}
                  >
                    <label>
                      Order ID
                      <input
                        value={orderId}
                        onChange={(event) => setOrderId(event.target.value)}
                        required
                        disabled={disabled}
                      />
                    </label>
                    <button className="button secondary" disabled={disabled}>
                      List drafts
                    </button>
                  </form>
                  <form
                    className="inline-form"
                    onSubmit={(event) => {
                      event.preventDefault();
                      loadDraft(draftId);
                    }}
                  >
                    <label>
                      Draft ID
                      <input
                        value={draftId}
                        onChange={(event) => setDraftId(event.target.value)}
                        required
                        disabled={disabled}
                      />
                    </label>
                    <button className="button secondary" disabled={disabled}>
                      Open draft
                    </button>
                  </form>
                </div>
                {drafts &&
                  (drafts.length ? (
                    <div className="table-wrap">
                      <table>
                        <thead>
                          <tr>
                            <th>Draft</th>
                            <th>Status</th>
                            <th>Version</th>
                            <th>
                              <span className="sr-only">Action</span>
                            </th>
                          </tr>
                        </thead>
                        <tbody>
                          {drafts.map((item) => (
                            <tr key={item.draft_id}>
                              <td className="identifier break-id">{item.draft_id}</td>
                              <td>
                                <span className={`status-pill ${item.status}`}>{item.status}</span>
                              </td>
                              <td>{item.version}</td>
                              <td className="number">
                                <button
                                  className="text-button"
                                  disabled={disabled}
                                  onClick={() => loadDraft(item.draft_id)}
                                >
                                  Open →
                                </button>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  ) : (
                    <Empty
                      title="No draft summaries returned"
                      text="Create a draft if your task permits one."
                    />
                  ))}
                <p className="small muted panel-footnote">
                  A summary does not grant access to the draft's full contents.
                </p>
              </section>
              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <span className="eyebrow">{draft ? 'EDIT PROPOSAL' : 'PREPARE PROPOSAL'}</span>
                    <h2>{draft ? 'Update draft' : 'Create a draft'}</h2>
                  </div>
                  {draft && (
                    <span className={`status-pill ${draft.status}`}>
                      {draft.status} · v{draft.version}
                    </span>
                  )}
                </div>
                {acknowledgment && (
                  <div className="save-confirmation">
                    <strong>Saved {acknowledgment.draft_id}</strong>
                    <span>Version {acknowledgment.version}</span>
                    {!draft && (
                      <p>
                        The API returned an acknowledgment without draft detail. Open the draft
                        separately if you have read permission.
                      </p>
                    )}
                  </div>
                )}
                {writeUncertain && (
                  <p className="locked-notice">
                    Inspect saved drafts and reload the saved record before editing again. Choose
                    New draft only to start a separate proposal.
                  </p>
                )}
                {editor ? (
                  <DraftEditor
                    key={
                      editor.kind === 'existing'
                        ? `${editor.draft.draft_id}:${editor.draft.version}`
                        : editor.key
                    }
                    target={editor}
                    disabled={disabled || writeUncertain}
                    pending={pending === 'Draft updated' || pending === 'Draft created'}
                    order={order}
                    project={project}
                    onSave={saveDraft}
                    onFeedback={(kind, title, message) => setNotice({ kind, title, message })}
                  />
                ) : (
                  <Empty
                    title="Choose a draft operation"
                    text="Open a saved draft, or enter an order ID above and choose New draft."
                  />
                )}
              </section>
            </>
          )}
          <footer className="workspace-footer">
            <span>Project order service</span>
            <span>Manual development UI · Outside measured agent runs</span>
          </footer>
        </main>
      </div>
    </div>
  );
}

function Empty({ title, text }: { title: string; text: string }) {
  return (
    <div className="empty-state">
      <span className="empty-icon" aria-hidden="true">
        ▤
      </span>
      <div>
        <strong>{title}</strong>
        <p>{text}</p>
      </div>
    </div>
  );
}
