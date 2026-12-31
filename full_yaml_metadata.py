import typing

import yaml
from markdown import Extension, Markdown
from markdown.preprocessors import Preprocessor


class FullYamlMetadataExtension(Extension):
    """Extension for parsing YAML metadata part with Python-Markdown."""

    def __init__(self, **kwargs: typing.Any):
        self.config = {
            "allow_undelimited": [
                False,
                "Allow a YAML mapping before the first blank line without delimiters.",
            ],
            "yaml_loader": [
                yaml.FullLoader,
                "YAML loader to use. Default: yaml.FullLoader",
            ],
        }
        super().__init__(**kwargs)

    def extendMarkdown(self, md: Markdown, *args: typing.Any, **kwargs: typing.Any) -> None:
        md.registerExtension(self)
        md.Meta = None  # type: ignore
        md.preprocessors.register(
            FullYamlMetadataPreprocessor(md, self.getConfigs()), "full_yaml_metadata", 1
        )


class FullYamlMetadataPreprocessor(Preprocessor):
    """Preprocess markdown content with YAML metadata parsing.

    YAML block is delimited by '---' at start and '...' or '---' at end.

    """

    def __init__(self, md: Markdown, config: typing.Dict[str, typing.Any]):
        super().__init__(md)
        self.config = config

    def run(self, lines: typing.List[str]) -> typing.List[str]:
        loader = self.config.get("yaml_loader", yaml.FullLoader)
        if self.config.get("allow_undelimited") and lines[0].rstrip(" ") != "---":
            metadata, lines = self._parse_undelimited(lines, loader)
        else:
            meta_lines, lines = self.split_by_meta_and_content(lines)
            metadata = yaml.load("\n".join(meta_lines), Loader=loader)
        self.md.Meta = metadata  # type: ignore
        return lines

    @staticmethod
    def _parse_undelimited(
        lines: typing.List[str], loader: typing.Any
    ) -> typing.Tuple[typing.Any, typing.List[str]]:
        if "" not in lines:
            return None, lines
        end = lines.index("")
        body_start = end + 1
        body = lines[body_start:]
        # Python-Markdown appends blank lines even to a single paragraph.
        if not any(body):
            return None, lines
        try:
            metadata = yaml.load("\n".join(lines[:end]), Loader=loader)
        except yaml.YAMLError:
            return None, lines
        if not isinstance(metadata, dict):
            return None, lines
        return metadata, body

    @staticmethod
    def split_by_meta_and_content(
        lines: typing.List[str],
    ) -> typing.Tuple[typing.List[str], typing.List[str]]:
        meta_lines: typing.List[str] = []
        if lines[0].rstrip(" ") != "---":
            return meta_lines, lines

        lines.pop(0)
        for line in lines:  # type: str
            if line.rstrip(" ") in ("---", "..."):
                content_starts_at = lines.index(line) + 1
                lines = lines[content_starts_at:]
                break

            meta_lines.append(line)

        return meta_lines, lines


def makeExtension(*args: typing.Any, **kwargs: typing.Any) -> FullYamlMetadataExtension:
    return FullYamlMetadataExtension(*args, **kwargs)
