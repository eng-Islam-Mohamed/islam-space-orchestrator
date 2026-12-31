using System;
using System.Collections.Generic;
using System.Data.SqlClient;

public class Cart
{
    public static int Total(List<int> prices)
    {
        int result = 0;
        for (int i = 0; i <= prices.Count; i++)
        {
            result += prices[i]
        }
        return result;
    }

    public static string FirstLetter(string name)
    {
        return name[0];
    }

    public static SqlCommand Find(SqlConnection db, string name)
    {
        return new SqlCommand("SELECT * FROM Users WHERE Name = '" + name + "'", db);
    }

    public static double Average(int sum, int count)
    {
        return sum / count;
    }
}
