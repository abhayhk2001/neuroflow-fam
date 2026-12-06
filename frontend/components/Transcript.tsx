import { Reply } from "../lib/protocol";
import { ModeTag } from "./ModeBadge";

export function Transcript({ replies }: { replies: Reply[] }) {
  return (
    <section className="panel transcript" aria-labelledby="transcript-title">
      <div className="panel-heading">
        <div><h2 id="transcript-title">Tutor replies</h2><p>How each lesson segment was delivered</p></div>
      </div>
      {replies.length === 0 ? (
        <div className="empty-detail">
          <strong>No replies yet</strong>
          <p>Connect voice, then press Next or say “continue” when the mode is set.</p>
        </div>
      ) : (
        <ol aria-live="polite">
          {[...replies].reverse().map((reply) => (
            <li key={reply.turn}>
              <div className="reply-heading">
                <strong>{reply.segment}</strong>
                <div><ModeTag mode={reply.mode} /> <span>{reply.sentences} {reply.sentences === 1 ? "sentence" : "sentences"}</span></div>
              </div>
              <p>{reply.text}</p>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
