import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";

const location = fileURLToPath(new URL("./skills/agent-task/SKILL.md", import.meta.url));

function readSkill(source) {
  const frontmatter = source.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
  const name = frontmatter?.[1].match(/^name:\s*(.+)$/m)?.[1];
  const description = frontmatter?.[1].match(/^description:\s*(.+)$/m)?.[1];
  if (!frontmatter || !name || !description) {
    throw new Error(`cannot read agent-task skill metadata from ${location}`);
  }
  return { name, description, content: frontmatter[2] };
}

// Plugin.define is currently an identity helper, so exporting the documented
// object shape avoids shipping OpenCode's beta SDK dependency to every user.
// OpenCode V2 plugin and skill registration contracts:
// https://opencode.ai/v2/docs/build/plugins
export default {
  id: "agent-tasks",
  async setup(ctx) {
    const skill = readSkill(await readFile(location, "utf8"));
    await ctx.skill.transform((editor) => {
      editor.add({
        id: skill.name,
        name: skill.name,
        description: skill.description,
        location,
        content: skill.content,
      });
    });
  },
};
