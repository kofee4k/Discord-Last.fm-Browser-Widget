using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Web.Script.Serialization;

internal static class LastFmWidgetHost
{
    private const int MaxMessage = 1000000;

    private static byte[] ReadExact(Stream input, int count)
    {
        byte[] buffer = new byte[count];
        int offset = 0;
        while (offset < count)
        {
            int read = input.Read(buffer, offset, count - offset);
            if (read == 0) throw new EndOfStreamException("Unexpected end of native message.");
            offset += read;
        }
        return buffer;
    }

    private static void Reply(Stream output, JavaScriptSerializer serializer, object value)
    {
        byte[] payload = Encoding.UTF8.GetBytes(serializer.Serialize(value));
        byte[] header = BitConverter.GetBytes(payload.Length);
        output.Write(header, 0, header.Length);
        output.Write(payload, 0, payload.Length);
        output.Flush();
    }

    private static object Handle(string input, JavaScriptSerializer serializer)
    {
        var envelope = serializer.DeserializeObject(input) as Dictionary<string, object>;
        if (envelope == null || !envelope.ContainsKey("type") || !Equals(envelope["type"], "SAVE_PROFILE"))
            throw new InvalidDataException("Unsupported message.");
        var profile = envelope.ContainsKey("profile") ? envelope["profile"] as Dictionary<string, object> : null;
        if (profile == null || !profile.ContainsKey("source") || !Equals(profile["source"], "browser_dom"))
            throw new InvalidDataException("Invalid profile payload.");
        string url = profile.ContainsKey("url") ? profile["url"] as string : null;
        if (url == null || !url.StartsWith("https://www.last.fm/user/", StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("Only public Last.fm user profile URLs are accepted.");

        string directory = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "LastfmDiscordWidget");
        Directory.CreateDirectory(directory);
        string destination = Path.Combine(directory, "browser_profile.json");
        var pages = new List<object>();
        if (File.Exists(destination))
        {
            try
            {
                var previous = serializer.DeserializeObject(File.ReadAllText(destination, Encoding.UTF8)) as Dictionary<string, object>;
                if (previous != null && previous.ContainsKey("username") && Equals(previous["username"], profile["username"]))
                {
                    if (previous.ContainsKey("pages") && previous["pages"] is ArrayList)
                        foreach (object previousPage in (ArrayList)previous["pages"]) pages.Add(previousPage);
                    else if (previous.ContainsKey("source") && Equals(previous["source"], "browser_dom"))
                        pages.Add(previous);
                }
            }
            catch { pages.Clear(); }
        }
        string pageUrl = profile.ContainsKey("capture_key") ? Convert.ToString(profile["capture_key"]) : url;
        int existingIndex = pages.FindIndex(item => {
            var oldPage = item as Dictionary<string, object>;
            if (oldPage == null) return false;
            string oldKey = oldPage.ContainsKey("capture_key") ? Convert.ToString(oldPage["capture_key"]) :
                (oldPage.ContainsKey("url") ? Convert.ToString(oldPage["url"]) : "");
            return Equals(oldKey, pageUrl);
        });
        if (existingIndex >= 0) pages[existingIndex] = profile;
        else pages.Add(profile);
        while (pages.Count > 20) pages.RemoveAt(0);
        var collection = new Dictionary<string, object> {
            { "source", "browser_dom_collection" },
            { "username", profile.ContainsKey("username") ? profile["username"] : "" },
            { "updated_at", DateTime.UtcNow.ToString("o") },
            { "page_count", pages.Count },
            { "pages", pages }
        };
        string temporary = Path.Combine(directory, Guid.NewGuid().ToString("N") + ".tmp");
        File.WriteAllText(temporary, serializer.Serialize(collection), new UTF8Encoding(false));
        if (File.Exists(destination))
        {
            try { File.Replace(temporary, destination, null); }
            catch { File.Delete(destination); File.Move(temporary, destination); }
        }
        else File.Move(temporary, destination);
        return new Dictionary<string, object> { { "ok", true }, { "path", destination }, { "page_count", pages.Count } };
    }

    public static void Main()
    {
        Stream input = Console.OpenStandardInput();
        Stream output = Console.OpenStandardOutput();
        var serializer = new JavaScriptSerializer { MaxJsonLength = 10000000 };
        try
        {
            byte[] header = new byte[4];
            int first = input.Read(header, 0, 4);
            if (first == 0) return;
            if (first < 4) header = ReadRest(input, header, first);
            int length = BitConverter.ToInt32(header, 0);
            if (length < 0 || length > MaxMessage) throw new InvalidDataException("Native message too large.");
            string message = Encoding.UTF8.GetString(ReadExact(input, length));
            Reply(output, serializer, Handle(message, serializer));
        }
        catch (Exception ex)
        {
            Reply(output, serializer, new Dictionary<string, object> { { "ok", false }, { "error", ex.Message } });
        }
    }

    private static byte[] ReadRest(Stream input, byte[] header, int alreadyRead)
    {
        int offset = alreadyRead;
        while (offset < 4)
        {
            int read = input.Read(header, offset, 4 - offset);
            if (read == 0) throw new EndOfStreamException("Incomplete native message header.");
            offset += read;
        }
        return header;
    }
}
