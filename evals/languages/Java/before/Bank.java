import java.sql.Connection;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;

public class Bank {
    private final List<Integer> moves = new ArrayList<>();
    private int balance;

    public void deposit(int amount) { balance = amount; moves.add(amount); }

    public void withdraw(int amount) {
        if (amount > balance) System.out.println("Not enough money");
        balance -= amount;
        moves.add(-amount);
    }

    public boolean sameOwner(String first, String second) { return first == second; }

    public double averageMove() {
        int total = 0;
        for (int move : moves) total += move;
        return total / moves.size();
    }

    public void removeMove(int value) {
        for (Integer move : moves) if (move == value) moves.remove(move);
    }

    public ResultSet find(Connection db, String owner) throws SQLException {
        return db.createStatement().executeQuery("SELECT * FROM accounts WHERE owner = '" + owner + "'");
    }

    public int getBalance() { return balance; }
}
