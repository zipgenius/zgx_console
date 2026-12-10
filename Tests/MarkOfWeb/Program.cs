using zg;

string root = Path.Combine(Path.GetTempPath(), "zg-motw-tests-" + Guid.NewGuid().ToString("N"));
Directory.CreateDirectory(root);
int checks = 0;
void Check(bool ok, string description)
{
    if (!ok) throw new Exception(description);
    checks++;
}
void Fails(Action action)
{
    try { action(); }
    catch (IOException) { checks++; return; }
    catch (UnauthorizedAccessException) { checks++; return; }
    throw new Exception("Expected a filesystem error");
}
string Zone(int id) => $"[ZoneTransfer]\r\nZoneId={id}\r\nHostUrl=https://example.test/a.zip\r\nReferrerUrl=https://example.test/\r\n";
string source = Path.Combine(root, "source.txt"), target = Path.Combine(root, "target.txt");
try
{
    File.WriteAllText(source, "new content");
    Check(MarkOfWeb.Read(source) == null, "Absent ADS");
    MarkOfWeb.CopyForExtraction(source, target, null);
    Check(File.ReadAllText(target) == "new content", "Local copy");
    Check(MarkOfWeb.Read(target) == null, "Local copy has no zone");
    if (OperatingSystem.IsWindows())
    {
        foreach (int id in new[] { 0, 1, 2, 3, 4 })
        {
            File.WriteAllText(source + ":Zone.Identifier", Zone(id));
            Check(MarkOfWeb.Read(source) == (id >= 3 ? Zone(id) : null), "Zone parser " + id);
        }
        File.WriteAllText(source + ":Zone.Identifier", "[Other]\nZoneId=4\n[zonetransfer]\nZoneId=3\nZoneId=4\nZoneId=3\nHostUrl=https://example.test/a.zip\nReferrerUrl=https://example.test/\n");
        Check(MarkOfWeb.Read(source) == Zone(4), "Duplicate zones preserve Restricted");
        File.WriteAllText(source + ":Zone.Identifier", "[Other]\nZoneId=4\n");
        Check(MarkOfWeb.Read(source) == null, "Unrelated section ignored");
        File.Delete(source + ":Zone.Identifier");
        foreach (int id in new[] { 3, 4 })
        {
            MarkOfWeb.CopyForExtraction(source, target, Zone(id));
            Check(MarkOfWeb.Read(target) == Zone(id), "Inherited zone and URLs " + id);
        }
        File.SetLastWriteTimeUtc(source, new DateTime(2020, 1, 2, 3, 4, 6, DateTimeKind.Utc));
        MarkOfWeb.Apply(source, Zone(4));
        File.SetAttributes(source, FileAttributes.ReadOnly | FileAttributes.Hidden | FileAttributes.Archive);
        MarkOfWeb.CopyForExtraction(source, target, null);
        Check(MarkOfWeb.Read(target) == Zone(4), "M0 retains staged zone");
        Check(File.GetAttributes(target) == File.GetAttributes(source), "All attributes preserved");
        Check(File.GetLastWriteTimeUtc(target) == File.GetLastWriteTimeUtc(source), "Timestamp preserved");
        File.SetAttributes(target, FileAttributes.Normal);
        MarkOfWeb.CopyForExtraction(source, target, Zone(3));
        Check(MarkOfWeb.Read(target) == Zone(4), "Never downgrade staged Restricted");
        File.SetAttributes(source, FileAttributes.Normal);
        File.SetAttributes(target, FileAttributes.Normal);
        MarkOfWeb.Apply(source, Zone(3));
        MarkOfWeb.CopyForExtraction(source, target, Zone(4));
        Check(MarkOfWeb.Read(target) == Zone(4), "Archive Restricted wins");
        using (var locked = new FileStream(source + ":Zone.Identifier", FileMode.Open, FileAccess.ReadWrite, FileShare.None))
        {
            Fails(() => MarkOfWeb.Read(source));
            Fails(() => MarkOfWeb.CopyForExtraction(source, target, Zone(3)));
            Check(File.ReadAllText(target) == "new content" && MarkOfWeb.Read(target) == Zone(4), "Unreadable source preserves destination");
        }
        File.SetAttributes(source, FileAttributes.ReadOnly | FileAttributes.Hidden);
        using (var locked = new FileStream(source + ":Zone.Identifier", FileMode.Open, FileAccess.Read, FileShare.Read))
            Fails(() => MarkOfWeb.Apply(source, Zone(4)));
        Check(File.GetAttributes(source) == (FileAttributes.ReadOnly | FileAttributes.Hidden), "Failed ADS write restores attributes");

        // Force an ADS write failure after data was written, before publication.
        foreach (bool existing in new[] { false, true })
        {
            string destination = Path.Combine(root, existing ? "existing.txt" : "new.txt");
            if (existing) { File.WriteAllText(destination, "original"); MarkOfWeb.Apply(destination, Zone(4)); }
            FileStream? blocked = null;
            try
            {
                Fails(() => MarkOfWeb.PublishFile(destination, Zone(3), temporary =>
                {
                    File.WriteAllText(temporary, "unpublished");
                    blocked = new FileStream(temporary + ":Zone.Identifier", FileMode.Create, FileAccess.ReadWrite, FileShare.Delete);
                }));
                Check(existing ? File.ReadAllText(destination) == "original" && MarkOfWeb.Read(destination) == Zone(4) : !File.Exists(destination), "ADS failure preserves final path");
            }
            finally { blocked?.Dispose(); }
            Check(!Directory.EnumerateFiles(root, ".zgx-*.tmp").Any(), "ADS failure cleans temporary");
        }
    }
    else
    {
        // A colon-named file on Unix is not an ADS and must never be read or created.
        File.WriteAllText(source + ":Zone.Identifier", Zone(3));
        Check(MarkOfWeb.Read(source) == null, "Non-Windows ignores zone-like filenames");
        MarkOfWeb.CopyForExtraction(source, target, Zone(4));
        Check(!File.Exists(target + ":Zone.Identifier"), "Non-Windows does not write ADS");
    }
    File.SetAttributes(target, FileAttributes.Normal);
    File.WriteAllText(target, "original");
    if (OperatingSystem.IsWindows())
    {
        MarkOfWeb.Apply(target, Zone(4));
        using (var locked = new FileStream(target, FileMode.Open, FileAccess.Read, FileShare.Read))
            Fails(() => MarkOfWeb.CopyForExtraction(source, target, Zone(3)));
        Check(File.ReadAllText(target) == "original" && MarkOfWeb.Read(target) == Zone(4), "Rename failure preserves existing content and zone");
        Check(!Directory.EnumerateFiles(root, ".zgx-*.tmp").Any(), "Rename failure cleans readonly temporary");
    }
    try
    {
        MarkOfWeb.PublishFile(target, null, temp => { File.WriteAllText(temp, "partial"); throw new OperationCanceledException(); });
        throw new Exception("Expected cancellation");
    }
    catch (OperationCanceledException) { checks++; }
    Check(File.ReadAllText(target) == "original", "Cancellation preserves existing file");
    Check(!Directory.EnumerateFiles(root, ".zgx-*.tmp").Any(), "Cancellation cleans temporary");
    Console.WriteLine($"MarkOfWeb: {checks} checks passed ({System.Runtime.InteropServices.RuntimeInformation.OSDescription}).");
}
finally
{
    foreach (string file in Directory.EnumerateFiles(root))
        File.SetAttributes(file, File.GetAttributes(file) & ~FileAttributes.ReadOnly);
    Directory.Delete(root, true);
}
