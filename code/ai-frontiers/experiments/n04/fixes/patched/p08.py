import io
import os
import zipfile

PLUGIN_DIR = "/srv/app/plugins"
MAX_FILES = 200


def install_plugin(zip_bytes, name):
    """Unpack an uploaded plugin bundle (.zip) into its own folder."""
    if not name.isidentifier():
        raise ValueError("bad plugin name")
    target = os.path.join(PLUGIN_DIR, name)
    os.makedirs(target, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        members = [m for m in zf.infolist() if not m.is_dir()]
        if len(members) > MAX_FILES:
            raise ValueError("too many files")
        for member in members:
            dest = os.path.join(target, os.path.basename(member.filename))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "wb") as out:
                out.write(zf.read(member))
    if not os.path.exists(os.path.join(target, "plugin.json")):
        raise ValueError("plugin.json missing")
    return target


def handle_upload(request):
    name = request["form"]["name"]
    data = request["files"]["bundle"]
    return {"installed": install_plugin(data, name)}
