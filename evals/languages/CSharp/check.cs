using System;
using System.IO;

class Check
{
    static void Right(bool value) { if (!value) throw new Exception("wrong"); }

    static void Main()
    {
        var school = new School();
        school.Add("a", 10);
        school.Add("a", 15);
        Right(school.Average("a") == 12.5);
        Right(school.Average("none") == 0);
        Right(school.ToNumber("x") == 0 && school.ToNumber("5") == 5);
        var folder = Path.Combine(Path.GetTempPath(), "school" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(folder);
        File.WriteAllText(Path.Combine(folder, "n.txt"), "hi");
        Right(school.ReadFile(folder, "n.txt") == "hi");
        bool refused = false;
        try { school.ReadFile(folder, "../secret.txt"); } catch (UnauthorizedAccessException) { refused = true; }
        Right(refused);
        Directory.Delete(folder, true);
        Console.WriteLine("RIGHT");
    }
}
