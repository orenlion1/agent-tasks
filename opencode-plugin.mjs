import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";

const skillPaths = ["agent-task", "workflow-artifact-naming", "open-edit-close-execute", "doc-storage", "profile-manager"].map((name) =>
  fileURLToPath(new URL(`./skills/${name}/SKILL.md`, import.meta.url)),
);

function readSkill(source, path) {
  const frontmatter = source.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
  const name = frontmatter?.[1].match(/^name:\s*(.+)$/m)?.[1];
  const description = frontmatter?.[1].match(/^description:\s*(.+)$/m)?.[1];
  if (!frontmatter || !name || !description) {
    throw new Error(`cannot read skill metadata from ${path}`);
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
    const skills = await Promise.all(skillPaths.map(async (path) => ({
      ...readSkill(await readFile(path, "utf8"), path), path,
    })));
    await ctx.skill.transform((editor) => {
      for (const skill of skills) {
        editor.add({ id: skill.name, ...skill });
      }
    });
  },
};
