using System.Text;

namespace zg;

// Archive members do not automatically inherit the archive's NTFS zone stream.
internal static class MarkOfWeb
{
    internal static string? Read(string path)
    {
        if (!OperatingSystem.IsWindows()) return null;
        string text;
        try { text = File.ReadAllText(path + ":Zone.Identifier"); }
        catch (FileNotFoundException) { return null; }
        bool zoneTransfer = false;
        int zone = 0;
        string? hostUrl = null, referrerUrl = null;
        using var reader = new StringReader(text);
        string? line;
        while ((line = reader.ReadLine()) != null)
        {
            line = line.Trim();
            if (line.StartsWith("[", StringComparison.Ordinal))
                zoneTransfer = line.Equals("[ZoneTransfer]", StringComparison.OrdinalIgnoreCase);
            else if (zoneTransfer)
            {
                int separator = line.IndexOf('=');
                if (separator < 0) continue;
                string key = line.Substring(0, separator).Trim();
                string value = line.Substring(separator + 1).Trim();
                if (key.Equals("ZoneId", StringComparison.OrdinalIgnoreCase)
                    && int.TryParse(value, out int id) && (id == 3 || id == 4)) zone = Math.Max(zone, id);
                else if (key.Equals("HostUrl", StringComparison.OrdinalIgnoreCase)) hostUrl = value;
                else if (key.Equals("ReferrerUrl", StringComparison.OrdinalIgnoreCase)) referrerUrl = value;
            }
        }
        // Preserve origin metadata, and never turn Restricted into Internet.
        if (zone == 0) return null;
        return "[ZoneTransfer]\r\nZoneId=" + zone + "\r\n"
            + (hostUrl == null ? "" : "HostUrl=" + hostUrl + "\r\n")
            + (referrerUrl == null ? "" : "ReferrerUrl=" + referrerUrl + "\r\n");
    }

    internal static void Apply(string path, string? zone)
    {
        if (zone == null || !OperatingSystem.IsWindows()) return;
        FileAttributes attributes = File.GetAttributes(path);
        bool readOnly = (attributes & FileAttributes.ReadOnly) != 0;
        if (readOnly) File.SetAttributes(path, attributes & ~FileAttributes.ReadOnly);
        try { File.WriteAllText(path + ":Zone.Identifier", zone, new UTF8Encoding(false)); }
        finally { if (readOnly) File.SetAttributes(path, attributes); }
    }

    // Copy and mark a sibling temporary before exposing the final filename.
    // M0 suppresses inheritance only; a staged file's existing MotW is retained.
    internal static void CopyForExtraction(string source, string destination, string? inheritedZone)
    {
        string? stagedZone = Read(source);
        string? zone = stagedZone == null ? inheritedZone
            : inheritedZone == null || stagedZone.Contains("ZoneId=4\r\n", StringComparison.Ordinal)
                ? stagedZone : inheritedZone;
        PublishFile(destination, zone, temporary => File.Copy(source, temporary, false), temporary =>
        {
            File.SetLastWriteTimeUtc(temporary, File.GetLastWriteTimeUtc(source));
            if (OperatingSystem.IsWindows())
                File.SetAttributes(temporary, File.GetAttributes(source));
        });
    }

    internal static void PublishFile(string destination, string? zone, Action<string> write,
        Action<string>? metadata = null)
    {
        string temporary = Path.Combine(Path.GetDirectoryName(destination)!, ".zgx-" + Guid.NewGuid().ToString("N") + ".tmp");
        try
        {
            write(temporary);
            Apply(temporary, zone);
            metadata?.Invoke(temporary);
            File.Move(temporary, destination, true);
        }
        finally
        {
            if (File.Exists(temporary))
            {
                File.SetAttributes(temporary, File.GetAttributes(temporary) & ~FileAttributes.ReadOnly);
                File.Delete(temporary);
            }
        }
    }
}
