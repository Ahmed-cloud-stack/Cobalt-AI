# RTL-001 — One-entry elastic buffer

The buffer decouples two synchronous ready/valid interfaces. Data width is
8 bits. All sampling occurs on rising edges of `clk`. A rising edge with
`rst=1` clears occupancy and takes priority over transfers.

- A push occurs when `in_valid && in_ready` at a non-reset edge.
- A pop occurs when `out_valid && out_ready` at a non-reset edge.
- `out_valid` means the register holds a pending byte. While valid, `out_data`
  is that byte and stays stable across stalled edges.
- `in_ready` is high when empty or when the current byte can be popped.
- A simultaneous pop and push emits the old byte and retains the new byte.
- An empty buffer registers incoming data and presents it on the next cycle.
  Output data is unspecified while invalid. No traffic is scored during reset.
