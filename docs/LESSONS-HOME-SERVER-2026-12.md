# Lessons from running AI agents on a home server

1. Record an owner and a reason for every intentional hold. A daily job removed a deliberate hold and started the video queue; the updated job now uses that record.
2. Name the affected model in an alarm and respect planned stops. A shared alarm stayed red for 80.4 hours after a small model was deliberately switched off, while the main text model was healthy apart from short stops.
3. Keep a second, independent recorder to confirm machine uptime. When the minute monitor went blind for 33 minutes, the second recorder showed the machine stayed up.
4. Copy the engine’s timing logs off the machine every day. Missing text timing logs left a gap that surviving daily token entries could not recover.

[Source article](https://rafikiaos.com/lab/genesis-december-2026/)
