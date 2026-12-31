using System;
using System.Collections.Generic;
using System.IO;

public class School
{
    private readonly Dictionary<string, List<int>> marks = new Dictionary<string, List<int>>();

    public void Add(string student, int mark)
    {
        if (!marks.TryGetValue(student, out var list))
        {
            list = new List<int>();
            marks[student] = list;
        }
        list.Add(mark);
    }

    public double Average(string student)
    {
        if (!marks.TryGetValue(student, out var list) || list.Count == 0) return 0;
        int total = 0;
        for (int i = 0; i < marks[student].Count; i++) total += marks[student][i];
        return (double)total / marks[student].Count;
    }

    public bool Passed(double average) { return average > 10; }

    public string ReadFile(string folder, string name)
    {
        string root = Path.GetFullPath(folder);
        string fullPath = Path.GetFullPath(Path.Combine(root, name));
        string prefix = root.EndsWith(Path.DirectorySeparatorChar.ToString(), StringComparison.Ordinal) ? root : root + Path.DirectorySeparatorChar;
        if (!fullPath.StartsWith(prefix, StringComparison.Ordinal)) throw new UnauthorizedAccessException();
        var reader = new StreamReader(fullPath);
        using (reader)
        {
            return reader.ReadToEnd();
        }
    }

    public int ToNumber(string text)
    {
        if (int.TryParse(text, out int value)) return value;
        return 0;
    }
}
