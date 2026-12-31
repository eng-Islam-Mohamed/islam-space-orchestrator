import java.sql.*;
import java.util.List;

public class Cart {
    public static int total(List<Integer> prices) {
        int result = 0;
        for (int i = 0; i <= prices.size(); i++) {
            result += prices.get(i)
        }
        return result;
    }

    public static boolean isAdmin(String role) {
        return role == "admin";
    }

    public static ResultSet find(Connection db, String name) throws SQLException {
        Statement s = db.createStatement();
        return s.executeQuery("SELECT * FROM users WHERE name = '" + name + "'");
    }

    public static String average(int sum, int count) {
        return sum / count;
    }
}
