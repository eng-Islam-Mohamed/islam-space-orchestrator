using System;
using System.Collections.Generic;
using System.IO;

public class School
{
    private readonly Dictionary<string, List<int>> marks = new Dictionary<string, List<int>>();

    public void Add(string student, int mark)
    {
        marks[student].Add(mark);
    }

    public double Average(string student)
    {
        int total = 0;
        for (int i = 1; i < marks[student].Count; i++) total += marks[student][i];
        return total / marks[student].Count;
    }

    public bool Passed(double average) { return average > 10; }

    public string ReadFile(string folder, string name)
    {
        var reader = new StreamReader(folder + "/" + name);
        return reader.ReadToEnd();
    }

    public int ToNumber(string text)
    {
        try { return int.Parse(text); } catch { }
        return 0;
    }
}
