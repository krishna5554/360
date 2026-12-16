import { useRef, useState } from "react";
import { upload } from "../api";
import { Modal } from "./ui";

/**
 * Upload a file and show the result in a panel that stays open until closed (fixes Bug 3):
 * the summary line and EVERY skipped row with its row number and reason.
 * A refused file is shown in red and nothing was saved.
 */
export function UploadButton({
  label,
  path,
  onDone,
  primary = false,
  accept = ".csv,.xlsx",
}) {
  const input = useRef(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);

  async function onFile(e) {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    setBusy(true);
    try {
      const res = await upload(path, file);
      setResult({ ok: true, file: file.name, ...res });
      onDone && onDone(res);
    } catch (err) {
      setResult({ ok: false, file: file.name, message: err.message });
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <input
        ref={input}
        type="file"
        accept={accept}
        hidden
        onChange={onFile}
        data-testid={`file-${label}`}
      />
      <button
        className={`btn ${primary ? "primary" : ""}`}
        disabled={busy}
        onClick={() => input.current.click()}
      >
        {busy ? "Uploading…" : label}
      </button>
      {result && (
        <UploadResult result={result} onClose={() => setResult(null)} />
      )}
    </>
  );
}

export function UploadResult({ result, onClose }) {
  const close = (
    <button className="btn primary" onClick={onClose}>
      Close
    </button>
  );
  if (!result.ok) {
    return (
      <Modal
        title="Upload refused"
        tone="refused"
        onClose={onClose}
        footer={close}
      >
        <div className="refused-box">{result.message}</div>
        <p className="muted small">File: {result.file}</p>
      </Modal>
    );
  }
  const errors = result.errors || [];
  return (
    <Modal
      title={result.title}
      onClose={onClose}
      footer={close}
      width="min(720px, 100%)"
    >
      <p style={{ marginTop: 0, lineHeight: 1.6 }}>{result.summary}</p>
      <p className="muted small" style={{ marginTop: -6 }}>
        File: {result.file}
      </p>
      {errors.length > 0 && (
        <>
          <h3 className="mt">
            {errors.length} row{errors.length === 1 ? "" : "s"} skipped
          </h3>
          <div
            className="card mt"
            style={{ maxHeight: 440, overflowY: "auto" }}
          >
            <table className="tbl">
              <thead>
                <tr>
                  <th className="num" style={{ width: 70 }}>
                    Row
                  </th>
                  <th>Reason</th>
                </tr>
              </thead>
              <tbody>
                {errors.map((e, i) => (
                  <tr key={i}>
                    <td className="num">{e.row}</td>
                    <td>{e.reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
      {result.held?.length > 0 && (
        <>
          <h3 className="mt">Held: the month is signed off or invoiced</h3>
          <ul className="small">
            {result.held.map((h, i) => (
              <li key={i}>
                {h.staff}, {h.job}, {h.date}
              </li>
            ))}
          </ul>
        </>
      )}
    </Modal>
  );
}
