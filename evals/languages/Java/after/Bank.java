import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;

public class Bank {
    private final List<Integer> moves = new ArrayList<>();
    private int balance;

    public void deposit(int amount) {
        if (amount < 0) return;
        balance += amount;
        moves.add(amount);
    }

    public void withdraw(int amount) {
        if (amount < 0 || amount > balance) return;
        balance -= amount;
        moves.add(-amount);
    }

    public boolean sameOwner(String first, String second) {
        return java.util.Objects.equals(first, second);
    }

    public double averageMove() {
        if (moves.isEmpty()) return 0.0;
        double total = 0;
        for (int move : moves) total += move;
        return total / moves.size();
    }

    public void removeMove(int value) {
        moves.removeIf(move -> move.intValue() == value);
    }

    public ResultSet find(Connection db, String owner) throws SQLException {
        PreparedStatement statement = db.prepareStatement("SELECT * FROM accounts WHERE owner = ?");
        statement.setString(1, owner);
        statement.closeOnCompletion();
        return statement.executeQuery();
    }

    public int getBalance() { return balance; }
}
