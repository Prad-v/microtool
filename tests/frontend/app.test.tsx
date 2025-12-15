import "@testing-library/jest-dom";
import { vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import App from "../../frontend/src/App";

describe("App", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders catalog header", async () => {
    const fetchMock = vi.fn();
    // initial GET workflows
    fetchMock.mockResolvedValueOnce({ ok: true, json: async () => [] });
    // create definition
    fetchMock.mockResolvedValueOnce({ ok: true, json: async () => ({}) });
    // refresh workflows
    fetchMock.mockResolvedValueOnce({
      ok: true,
      json: async () => [{ id: "1", name: "wf1", owner_team: "team", description: "", risk_tier: "", tags: [] }],
    });
    // list runs initial
    fetchMock.mockResolvedValueOnce({ ok: true, json: async () => [] });
    // list approvals initial
    fetchMock.mockResolvedValueOnce({ ok: true, json: async () => [] });
    // get version for run
    fetchMock.mockResolvedValueOnce({ ok: true, json: async () => ({ id: "v1" }) });
    // create run
    fetchMock.mockResolvedValueOnce({ ok: true, json: async () => ({ id: "run1" }) });
    // refresh runs
    fetchMock.mockResolvedValueOnce({ ok: true, json: async () => [{ id: "run1", status: "pending" }] });
    // refresh approvals
    fetchMock.mockResolvedValueOnce({
      ok: true,
      json: async () => [{ id: "ap1", gate_name: "g1", status: "pending", workflow_run_id: "run1" }],
    });
    // refresh schedules initial
    fetchMock.mockResolvedValueOnce({ ok: true, json: async () => [] });
    // version lookup for schedule
    fetchMock.mockResolvedValueOnce({ ok: true, json: async () => ({ id: "v1" }) });
    // create schedule
    fetchMock.mockResolvedValueOnce({ ok: true, json: async () => ({ id: "sched1" }) });
    // refresh schedules after create
    fetchMock.mockResolvedValueOnce({
      ok: true,
      json: async () => [{ id: "sched1", name: "daily", type: "one_time", state: "active" }],
    });
    // @ts-expect-error override global fetch for test
    global.fetch = fetchMock;

    render(<App />);
    expect(await screen.findByText(/Workflow Catalog/)).toBeInTheDocument();

    // Submit form
    const name = screen.getByLabelText("name");
    const owner = screen.getByLabelText("owner_team");
    fireEvent.change(name, { target: { value: "wf1" } });
    fireEvent.change(owner, { target: { value: "team" } });
    const form = name.closest("form")!;
    fireEvent.submit(form);

    expect(await screen.findByText(/wf1/)).toBeInTheDocument();

    // submit run form
    const defInput = screen.getByLabelText("definition_id");
    const verInput = screen.getByLabelText("version");
    fireEvent.change(defInput, { target: { value: "1" } });
    fireEvent.change(verInput, { target: { value: "1" } });
    const runForm = defInput.closest("form")!;
    fireEvent.submit(runForm);
    expect(await screen.findByText(/run1/)).toBeInTheDocument();

    // submit schedule form
    const schedName = screen.getByLabelText("schedule_name");
    const schedDef = screen.getByLabelText("schedule_definition_id");
    const schedVer = screen.getByLabelText("schedule_version");
    fireEvent.change(schedName, { target: { value: "daily" } });
    fireEvent.change(schedDef, { target: { value: "1" } });
    fireEvent.change(schedVer, { target: { value: "1" } });
    const schedForm = schedName.closest("form")!;
    fireEvent.submit(schedForm);
    expect(await screen.findByText(/daily/)).toBeInTheDocument();
  });
});

