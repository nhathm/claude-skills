---
name: "nhathm-wrap"
description: "Close out a work session: record where the current project stands, the one next action and any blocker in hub/now.md of the user's vault on GitHub, so the next session (and the nhathm Hub's Today page) can resume it. Use for /wrap, \"wrap\", \"chốt phiên\", \"kết thúc phiên\", \"lưu tiến độ\", or when the user says they are stopping work on a project."
---

# nhathm-wrap: chốt phiên làm việc vào `hub/now.md`

Cuối mỗi phiên, ghi 3 điều cho **một** project: đang ở đâu, việc tiếp theo (một việc cụ thể), có gì chặn. Lần sau mở Claude hoặc trang Hôm nay của Hub là biết làm tiếp từ đâu. Trả lời bằng ngôn ngữ người dùng đang viết (mặc định tiếng Việt), ngắn.

## Quy tắc
- Chỉ sửa **`hub/now.md`** trong repo vault, và chỉ qua `scripts/wrap_now.py`. Không sửa tay, không đụng file nào khác.
- Ghi qua **GitHub** (clone riêng → commit → push). **Không bao giờ** ghi vào thư mục vault trên máy (Obsidian/iCloud).
- Hỏi người dùng **tối đa 3 câu ngắn, gộp trong một tin**, chỉ khi không suy ra được từ phiên.
- Commit message tiếng Anh: `hub: wrap <project>`.

## 1. Setup
1. **Vault**: dòng `Vault: <owner>/<repo>` trong hướng dẫn Project, `CLAUDE.md`, prompt của task, hoặc tin nhắn. Không có → hỏi (một trong 3 câu); với Rio thường là `nhathm/claude-vault`.
2. **Thư mục skill** `SK` = thư mục chứa file SKILL.md này (claude.ai: `/home/claude/claude-skills/nhathm-wrap`). `NOW=$SK/scripts/wrap_now.py`.
3. **Clone vault** vào `V`:
   - claude.ai (có `/home/claude`): `add_repo` (access: push) cho repo vault, clone theo hướng dẫn của tool vào `/home/claude/<repo>`; đã có thì `git -C $V pull -q --rebase`.
   - Claude Code trên máy: `V=~/.cache/nhathm-wrap/<repo>`. Chưa có → clone thưa, chỉ lấy `hub/` (vài giây thay vì vài phút):
     `git clone -q --depth 1 --filter=blob:none --sparse git@github.com:<owner>/<repo>.git $V && git -C $V sparse-checkout set hub`
     (lỗi SSH thì thay URL bằng `https://github.com/<owner>/<repo>.git`). Đã có → `git -C $V pull -q --rebase`. Đây là clone riêng của skill, không phải vault Obsidian.
   - Lỗi quyền → báo một dòng (cần quyền push vào repo vault), dừng.
4. Git identity trống trong `$V` → `user.name "Claude"`, `user.email "noreply@anthropic.com"`.

## 2. Xác định project
- Xem các project đã có: `python3 -I $NOW $V show`.
- Tên project lấy từ phiên: Claude Code → tên repo đang làm (`basename "$(git rev-parse --show-toplevel)"`); claude.ai → tên Project, hoặc chủ đề chính của đoạn chat.
- Có tên gần giống trong `show` (khác hoa thường, viết tắt) → dùng **đúng tên đã có**, đừng tạo mục mới gần trùng.
- Phiên làm nhiều project → chọn project chính; người dùng nói rõ thì wrap từng cái (mỗi cái một lần chạy, một commit).
- Không đoán được → hỏi (một trong 3 câu).

## 3. Soạn 3 dòng
Suy từ phiên vừa làm (việc đã xong, PR/commit, lỗi còn lại, việc đã hẹn):
- **Where**: trạng thái hiện tại trong một câu, nêu cái đã xong và cái đang dở (vd `Bước D xong, Hub chạy ở claude-hub-zeta.vercel.app; PR #11 đã merge`).
- **Next**: **một** hành động cụ thể, bắt đầu bằng động từ, làm được ngay ở phiên sau (vd `Viết skill /wrap theo docs/next-session.md mục A`). Không liệt kê nhiều việc.
- **Blocked**: thứ đang chặn và ai gỡ (vd `Chờ Rio duyệt PR #12`), hoặc `none`.

Thiếu dữ kiện cho dòng nào thì mới hỏi; gộp mọi câu hỏi (kể cả vault, project) trong một tin, tối đa 3 câu.

## 4. Ghi và đẩy
```bash
python3 -I $NOW $V set "<project>" --where "<Where>" --next "<Next>" --blocked "<Blocked>"
git -C $V add hub/now.md
git -C $V commit -q -m "hub: wrap <project>"
git -C $V push -q origin HEAD
```
- Script lỗi (exit 2, `{"error": ...}`) → sửa đầu vào theo mã lỗi, chạy lại; không sửa file bằng tay.
- Push bị từ chối → `git -C $V pull -q --rebase` rồi push lại **một** lần. Xung đột trong `hub/now.md` (hiếm, khi hai phiên wrap cùng lúc) → `git -C $V rebase --abort`, `git -C $V reset -q --hard origin/HEAD`, chạy lại bước 4 từ lệnh `set`.

## 5. Trả lời
4 dòng: `Đã chốt <project>` · Where · Next · Blocked, kèm mã commit ngắn. Không giải thích thêm. Người dùng muốn sửa câu chữ → chạy lại `set` với nội dung mới (thêm một commit).

## Định dạng `hub/now.md` (hợp đồng dữ liệu, giữ ổn định)
```markdown
---
updated: 2026-12-09T10:30:00+07:00
---
# Now

## claude-hub
- Where: …
- Next: …
- Blocked: none
- Updated: 2026-12-09 10:30
```
- Front matter `updated` (ISO, giờ Việt Nam). Hub có thể thêm `focus: [...]`; script giữ nguyên mọi dòng front matter khác.
- Mỗi project một mục `## <tên>` với đúng 4 dòng trên. Cập nhật một project chỉ thay mục của nó; mục khác giữ nguyên từng byte.
- Hub đọc file này bằng `parseNow()` (`nhathm/claude-hub`, `packages/vault/src/now.ts`). Đổi định dạng thì phải sửa cả hai, kèm test.
